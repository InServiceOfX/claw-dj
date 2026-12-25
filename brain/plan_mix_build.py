"""Single plan-aware entry point for mix composition."""
from __future__ import annotations

import copy
import json
import os
import tempfile

from brain import order_constraints, plan_journal, plan_notes, plan_paths, transition_overrides
from brain.build_mix_plan import compose_mix_plan
from brain.stems import assert_vocals_layered
from brain.plan_mix_envelope import decorate
from brain.plan_revision import StalePlanError, file_rev, plan_rev, write_checked


def _validate_vocals_only_playback(plan: dict, notes: dict[str, str]) -> None:
    """Refuse a built plan that would ride a vocals-only stem by itself.

    Canonical: Get Up (Acapella) over Outta Control Instrumental — two
    decks, bed stays live, no solo `play_body`. A 32-beat dry body is
    still the vocal alone. The only sequential exception is an explicit
    `showcase_acapella` note.
    """
    assert_vocals_layered(plan, notes)


def check_segue_end(event: dict, outgoing_note: str, outgoing_label: str = "") -> None:
    """Refuse an album segue that would run the outgoing song past its end limit.

    The segue is what closes the outgoing deck, so its `outgoing_end_seconds`
    is where an ending skit is actually kept out of the mix.
    """
    from brain.build_mix_plan import source_end_limit, track_directives

    segue = (event.get("effects") or {}).get("album_segue") if isinstance(event.get("effects"), dict) else None
    if not isinstance(segue, dict):
        return
    limit, name = source_end_limit(track_directives({"dj_notes": outgoing_note or ""}))
    end = segue.get("outgoing_end_seconds")
    if limit is not None and isinstance(end, (int, float)) and float(end) > limit:
        raise ValueError(
            f"{outgoing_label or event.get('from_track') or 'the outgoing song'}: the album segue ends at "
            f"{float(end):g}s, after its {name}={limit:g}; end the segue before that"
        )


def over_too_soon(plan: dict, rows: list[dict]) -> list[str]:
    """A line for each song that is over before the plan blends out of it.

    An eleven-second skit cannot carry a lead-in and a blend: its deck runs dry
    and the mix goes quiet until the next song starts (2026-12-25).
    """
    lengths = {row["track_id"]: row.get("duration_seconds") for row in rows}
    lines = []
    for event in plan.get("events") or []:
        anchor = event.get("phase_anchor") if event.get("op") == "play_body" else None
        length = lengths.get(event.get("track_id"))
        if not isinstance(anchor, dict) or not anchor.get("grid_bpm") or not length:
            continue
        leaves = float(anchor["first_beat_seconds"]) + int(anchor["planned_anchor_beat_index"]) * 60.0 / float(anchor["grid_bpm"])
        if leaves >= float(length):
            lines.append(f"{event.get('track') or event['track_id']} is over after {float(length):.0f}s, before its blend out "
                         f"at {leaves:.0f}s: the mix would go quiet there. Leave it out of the set.")
    return lines


def second_read(plan: dict) -> dict:
    """The plan with the one-beat misses of the planner's own drum read settled.

    The last thing that moves a blend, so it sees the plan as it will play. A
    Build is worth more than this check: if it fails, the plan stays as it was.
    """
    from brain import backbeat_check

    settled = copy.deepcopy(plan)
    try:
        said = backbeat_check.in_plain_words(backbeat_check.settle_new_build(settled))
    except Exception as error:  # noqa: BLE001 - reported, and the finished plan is kept
        print(f"  [backbeat] the second snare read failed ({type(error).__name__}: {error}); "
              "every blend stays where the planner put it")
        return plan
    print(f"  [backbeat] {said}")
    return settled


def playlist_path(slug: str):
    return plan_paths.resolve(slug).playlist


def mix_plan_path(slug: str):
    return plan_paths.resolve(slug).mix_plan


def build(
    slug: str, *, profile=None, dj_format=None, seconds_per_track=None, base_rev=None, second_snare_read=True, **opts,
) -> dict:
    paths = plan_paths.resolve(slug)
    inputs_before = plan_rev(paths)
    if base_rev is not None and base_rev != inputs_before.token:
        raise StalePlanError(inputs_before.token)
    from brain.advanced_mix import is_generated, upgrade
    existing = json.loads(paths.mix_plan.read_text()) if paths.mix_plan.exists() else {}
    if existing.get("performance") and not is_generated(existing):
        raise ValueError(
            "This plan has an explicit musical performance. Generic Build cannot replace it. "
            "Edit its performance and compile with: python -m brain.performance_cli --plan " + slug
        )
    rows = json.loads(paths.playlist.read_text())
    track_ids = [row["track_id"] for row in rows]
    if len(track_ids) != len(set(track_ids)):
        raise ValueError("plan playlist contains duplicate track ids")
    notes = {item.track_id: item.note for item in plan_notes.get_effective(slug, track_ids)}
    constraints = order_constraints.with_dj_notes(slug, rows, order_constraints.from_activations(slug))
    before = file_rev(paths.mix_plan)
    fd, temporary_name = tempfile.mkstemp(prefix=".mix-build-", suffix=".json", dir=paths.root)
    os.close(fd)
    try:
        if "control_api_port" in opts and "control_port" not in opts:
            opts["control_port"] = opts.pop("control_api_port")
        # Beat-length overrides must reach compose/build_plan so previous_fade and
        # phase_anchor arithmetic match the runner. Technique/notes can still be
        # patched onto events after the structural plan exists. Load all stored
        # pair beat lengths (not only currently-adjacent ones) so a rebuild that
        # reorders still applies the override if the pair becomes adjacent.
        beats_by_pair = {
            (item.from_track_id, item.to_track_id): int(item.beats)
            for item in transition_overrides.load(slug)
            if item.beats is not None and not item.clear.get("beats")
        }
        plan = compose_mix_plan(
            playlist=paths.playlist,
            profile_name=profile or "dj-showcase",
            dj_format_name=dj_format or "none",
            seconds_per_track=seconds_per_track,
            out=type(paths.mix_plan)(temporary_name),
            dj_notes_lookup=notes,
            fixed_groups=[list(group) for group in constraints.groups],
            fixed_regions=list(constraints.regions),
            transition_beats_by_pair=beats_by_pair,
            **opts,
        )
        if constraints.notes:
            plan.setdefault("profile", {}).setdefault("order_notes", []).extend(constraints.notes)
        _validate_vocals_only_playback(plan, notes)
        built_ids = [track["track_id"] for track in plan.get("tracks", [])]
        expected = track_ids
        if opts.get("tracks") is None:
            if len(built_ids) != len(expected) or set(built_ids) != set(expected):
                raise ValueError("mix build did not preserve every included track exactly once")
        # Builder segments historically carried display labels only; pair ids
        # are added here so sparse overrides and attribution stay stable.
        for index, segment in enumerate(plan.get("segments", [])):
            if index + 1 < len(built_ids):
                segment["from_track_id"] = built_ids[index]
                segment["to_track_id"] = built_ids[index + 1]
        reconciled = transition_overrides.reconcile(built_ids, transition_overrides.load(slug))
        plan["segments"] = transition_overrides.merge(plan.get("segments", []), reconciled)
        override_by_pair = {(item.from_track_id, item.to_track_id): item for item in reconciled if item.state == "active"}
        transition_events = [event for event in plan.get("events", []) if event.get("op") == "transition"]
        for index, event in enumerate(transition_events):
            if index + 1 >= len(built_ids):
                break
            override = override_by_pair.get((built_ids[index], built_ids[index + 1]))
            if override is None:
                continue
            for field in ("technique", "showcase_move", "effects", "note"):
                value = getattr(override, field)
                if override.clear.get(field):
                    event.pop(field, None)
                elif value is not None:
                    event[field] = value
            if override.clear.get("beats"):
                event.pop("transition_beats", None)
            elif override.beats is not None:
                # Structural beats already applied inside build_plan; keep the
                # event field aligned and refuse silent drift.
                event["transition_beats"] = override.beats
            event["author"] = override.author.value if override.author else None
            check_segue_end(event, notes.get(built_ids[index], ""))
            if isinstance(event.get("effects"), dict) and "album_segue" in event["effects"]:
                # hands.run_mix_plan performs an album segue by itself: the outgoing
                # record plays to its chosen end and the next starts from its cue.
                # No sync, key bridge or fader blend of the derived transition applies.
                event["moves"] = ["album_segue"]
                for key in ("pitch_adjust_semitones", "pitch_adjust_target", "pitch_adjust_compatibility"):
                    event.pop(key, None)
        # Every acapella-over-instrumental pair gets the measured Stems-page layer
        # (snare timing from the vocal's full mix, a ridden tempo, a set level).
        from brain import mix_stem_layers
        for layer in mix_stem_layers.attach(plan, notes):
            state = "measured layer" if layer["measured"] else f"beatsync layer ({layer.get('reason')})"
            print(f"  [stems] {layer['vocal']} over {layer['instrumental']}: {state}")
        for line in over_too_soon(plan, rows):
            print(f"  [length] {line}")
            plan.setdefault("profile", {}).setdefault("order_notes", []).append(line)
        if second_snare_read:
            plan = second_read(plan)
        plan = upgrade(plan, paths.root / "advanced_mix.json", slug=slug)
        inputs_after = plan_rev(paths)
        if inputs_after.token != inputs_before.token:
            changed = [name for name, rev in inputs_before.files.items() if inputs_after.files.get(name) != rev]
            raise StalePlanError(inputs_after.token, changed_files=changed)
        plan = decorate(plan, slug, paths)
        after = write_checked(paths.mix_plan, plan, before)
    finally:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
    plan_journal.append(slug, "agent", "build_mix", {"track_count": plan.get("track_count")}, before, after)
    return plan
