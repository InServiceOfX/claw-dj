"""Stems page routes: vocals-only and instrumental-only tracks, and live layers.

GET  /api/stems                 both lists (?kind=vocals|instrumentals&q=&refresh=1)
POST /api/stems/kind            {track_id, kind}: hand override (auto clears it)
GET  /api/stems/beds            ?vocal_id=: instrumentals ranked for one vocal
GET  /api/stems/layer           live layer status (polled while playing)
POST /api/stems/layer           {vocal_id, bed_id, vocal_from_seconds?, count_shift_beats?,
                                 lead_bars?, vocal_level_db?, ending?, tempo_mode?, dry_run?,
                                 take_over?}: plan, or play live in Mixxx
                                 vocal_level_db: the vocal against the instrumental in dB; missing
                                   or null leaves the level to the planner (never read as 0)
                                 ending: fade_after_vocal (default) | play_out
                                 tempo_mode: match_vocal (default) | match_instrumental | compromise;
                                   a deck moved more than 8% is a warning in the plan, never a refusal
POST /api/stems/layer/stop      stop the layer (gentle 1.5 s fade, decks reset)
GET  /api/stems/analyze         {running, progress_lines, completed, error, ...}; read-only
POST /api/stems/analyze         {vocal_id, bed_id}: analyze the picked pair and the full mixes
                                 of the vocal's song (BPM and key on Mixxx's muted deck, then
                                 lyrics, chroma, phrases, beat timing). Never starts playback and
                                 never rewrites the current set's files.

GET  /api/stems/sources         ?q=: {sources: [...]}: full songs in the library to make stems
                                 from; each says has_stems, stale and status
                                 (ready | stale | running | missing). Read-only.
GET  /api/stems/separate        {running, track_id, phase, progress, progress_lines, completed,
                                 record, error}; read-only
POST /api/stems/separate        {track_id}: split one full song into drums, bass, other and
                                 vocals (about a minute on the CPU), cached as a stem file
                                 outside the library. Its vocal and its instrumental then
                                 appear in the two lists, marked separated, each with its own
                                 id. Never touches Mixxx or the original file. One job at a
                                 time: another song meanwhile is 409. A mix or a layer playing
                                 is no reason to refuse; the work runs at low priority.

GET  /api/stems/remixes         {remixes: [...]}: saved remixes, newest first, each without its
                                 plan and with only its file name. Read-only.
POST /api/stems/remixes         exactly one of:
                                 {action: "save", name}       keep the last layer that was planned
                                     or played to its end without failing (the server's own copy;
                                     a client can never send a plan)
                                 {action: "load", remix_id}   its tracks and choices, for the form
                                 {action: "plan", remix_id}   dry-run the saved plan as it stands
                                 {action: "play", remix_id, play_now: true}   play it live
                                 {action: "remove", remix_id, confirm: true}  delete that one file
                                 400 malformed or nothing to save; 404 unknown remix; 409 another
                                 live operation is in the way; 422 a track's file is gone or a
                                 separated part's stems are missing or stale (before Mixxx).

Starting a layer is only ever a button press. Nothing here renders a mix: a stem file is
a cache of one song's parts, and the layer still plays live in Mixxx.
"""
from __future__ import annotations

import math
import re

from brain.api.common import ApiError

ANALYZE_ACTION = "/api/stems/analyze"
SEPARATE_ACTION = "/api/stems/separate"
MISSING_STEMS = re.compile(r"Make stems|not been separated yet|did not load .* as stems", re.IGNORECASE)
MISSING_ANALYSIS = re.compile(r"tempo is unknown|need analyzing|no BPM", re.IGNORECASE)
ENDINGS = ("fade_after_vocal", "play_out")
TEMPO_MODES = ("match_vocal", "match_instrumental", "compromise")


def _one(query: dict, key: str, default: str = "") -> str:
    return (query.get(key) or [default])[0]


def list_stems(app, params, method, body, query, headers=None):
    try:
        result = app.stem_list(kind=_one(query, "kind") or None, search=_one(query, "q"),
                               refresh=_one(query, "refresh") == "1")
    except ValueError as error:
        raise ApiError(400, "bad_kind", str(error)) from error
    return result, 200


def set_kind(app, params, method, body, query, headers=None):
    track_id, kind = str(body.get("track_id") or ""), str(body.get("kind") or "")
    if not track_id or not kind:
        raise ApiError(400, "missing_field", "track_id and kind are required")
    try:
        return app.set_stem_kind(track_id, kind), 200
    except KeyError as error:
        raise ApiError(404, "unknown_track", str(error)) from error
    except ValueError as error:           # a separated part, or an unknown kind
        raise ApiError(400, "bad_kind", str(error)) from error


def beds(app, params, method, body, query, headers=None):
    vocal_id = _one(query, "vocal_id")
    if not vocal_id:
        raise ApiError(400, "missing_field", "vocal_id is required")
    return app.stem_beds(vocal_id, limit=min(50, int(_one(query, "limit", "12")))), 200


def _with_analysis_guidance(status: dict) -> dict:
    """A plan or play that failed for want of a tempo says so in plain words and names
    the Analyze action. It never names a command-line flag or claims analysis has run."""
    error = str(status.get("error") or "")
    if MISSING_STEMS.search(error):
        # The planner and the performer already say this in plain words and name the page action.
        plain = error if "Make stems" in error else f"{error} Use Make stems for the song, then plan or play again."
        return {**status, "needs_stems": True, "stems_action": SEPARATE_ACTION, "detail": error, "error": plain}
    if not MISSING_ANALYSIS.search(error):
        return status
    return {**status, "needs_analysis": True, "analyze_action": ANALYZE_ACTION, "detail": error,
            "error": "The tempo of one of these tracks is not known yet because it has not been analyzed. "
                     "Press Analyze this pair, wait for it to finish, then plan or play again."}


def layer(app, params, method, body, query, headers=None):
    if method == "GET":
        return _with_analysis_guidance(app.stem_layer_status()), 200
    # Every new attempt starts with nothing to save, even one refused just below.
    app.clear_stem_remix_eligibility()
    # Checked before any child process, deck or Mixxx command is touched.
    level = body.get("vocal_level_db")
    if level is not None and (isinstance(level, bool) or not isinstance(level, (int, float)) or not math.isfinite(level)):
        raise ApiError(400, "bad_vocal_level", "vocal_level_db must be a number of dB, or null for the calculated level")
    for key, allowed in (("ending", ENDINGS), ("tempo_mode", TEMPO_MODES)):
        if key in body and (not isinstance(body[key], str) or body[key] not in allowed):
            raise ApiError(400, f"bad_{key}", f"{key} must be one of: {', '.join(allowed)}")
    try:
        return _with_analysis_guidance(app.start_stem_layer(body)), 200
    except ValueError as error:
        raise ApiError(409, "layer_refused", str(error)) from error


def layer_stop(app, params, method, body, query, headers=None):
    return app.stop_stem_layer(), 200


def analyze(app, params, method, body, query, headers=None):
    if method == "GET":
        return app.stem_analysis_status(), 200
    # Checked before any worker, Mixxx connection or library write.
    for key in ("vocal_id", "bed_id"):
        if not isinstance(body.get(key), str) or not body[key].strip():
            raise ApiError(400, "missing_field", "choose one vocal and one instrumental to analyze")
    try:
        return app.start_stem_analysis(body), 200
    except KeyError as error:
        raise ApiError(404, "unknown_track", str(error.args[0] if error.args else error)) from error
    except ValueError as error:
        raise ApiError(409, "analysis_refused", str(error)) from error


def sources(app, params, method, body, query, headers=None):
    return {"sources": app.stem_sources(_one(query, "q"), limit=min(100, int(_one(query, "limit", "40"))))}, 200


def separate(app, params, method, body, query, headers=None):
    from brain import stem_separation

    if method == "GET":
        return app.stem_separation_status(), 200
    # Checked before any worker starts.
    if not isinstance(body.get("track_id"), str) or not body["track_id"].strip():
        raise ApiError(400, "missing_field", "choose one full song to make stems from")
    try:
        return app.start_stem_separation(body), 200
    except stem_separation.SeparationBusy as error:
        raise ApiError(409, "separation_busy", str(error)) from error
    except KeyError as error:
        raise ApiError(404, "unknown_track", str(error.args[0] if error.args else error)) from error
    except ValueError as error:
        raise ApiError(400, "not_a_full_song", str(error)) from error


REMIX_ACTIONS = {"save": {"action", "name"}, "load": {"action", "remix_id"}, "plan": {"action", "remix_id"},
                 "play": {"action", "remix_id", "play_now"}, "remove": {"action", "remix_id", "confirm"}}


def _remix_summary(record: dict) -> dict:
    """What a browser may see of a saved remix: no plan, and its file name rather than a full path."""
    safe = {key: value for key, value in record.items() if key != "plan"}
    if safe.get("path"):
        safe["path"] = str(safe["path"]).replace("\\", "/").rsplit("/", 1)[-1]
    return safe


def remixes(app, params, method, body, query, headers=None):
    from brain import stem_remixes

    if method == "GET":
        return {"remixes": [_remix_summary(record) for record in app.stem_remix_list()]}, 200
    # Everything is checked before any adapter is called: the action and its exact keys.
    if not isinstance(body, dict):
        raise ApiError(400, "bad_request", "send one saved-remix action")
    action = body.get("action")
    if not isinstance(action, str) or action not in REMIX_ACTIONS:
        raise ApiError(400, "bad_action", "action must be one of: save, load, plan, play, remove")
    if set(body) != REMIX_ACTIONS[action]:
        raise ApiError(400, "bad_fields", f"{action} takes exactly: {', '.join(sorted(REMIX_ACTIONS[action]))}")
    key = "name" if action == "save" else "remix_id"
    if not isinstance(body[key], str) or not body[key].strip():
        raise ApiError(400, "bad_fields", f"{key} must be some text")
    if action == "play" and body["play_now"] is not True:
        raise ApiError(400, "not_authorized", "playing a saved remix needs play_now: true (the Play in Mixxx now tick)")
    if action == "remove" and body["confirm"] is not True:
        raise ApiError(400, "not_confirmed", "removing a saved remix needs confirm: true")
    try:
        if action == "save":
            return {"saved": _remix_summary(app.save_stem_remix(body["name"]))}, 200
        if action == "load":
            record = app.load_stem_remix(body["remix_id"])
            return {"remix": {**_remix_summary(record), "plan": record.get("plan")}}, 200
        if action == "remove":
            app.remove_stem_remix(body["remix_id"])
            return {"removed": body["remix_id"]}, 200
        start = app.plan_saved_stem_remix if action == "plan" else app.play_saved_stem_remix
        return _with_analysis_guidance(start(body["remix_id"])), 200
    except KeyError:
        raise ApiError(404, "unknown_remix", "that saved remix is not there any more") from None
    except stem_remixes_refusal() as error:
        raise ApiError(422, "cannot_replay", str(error)) from None
    except RuntimeError as error:                 # another live operation is in the way
        raise ApiError(409, "busy", str(error)) from None
    except ValueError as error:
        raise ApiError(400, "refused", str(error)) from None


def stem_remixes_refusal():
    """The exception a saved remix raises when its tracks or stems are no longer usable."""
    from hands.stem_layer import SavedRemixRefused

    return SavedRemixRefused


ROUTES = (
    ("/api/stems", ("GET",), list_stems),
    ("/api/stems/kind", ("POST",), set_kind),
    ("/api/stems/beds", ("GET",), beds),
    ("/api/stems/layer", ("GET", "POST"), layer),
    ("/api/stems/layer/stop", ("POST",), layer_stop),
    ("/api/stems/analyze", ("GET", "POST"), analyze),
    ("/api/stems/sources", ("GET",), sources),
    ("/api/stems/separate", ("GET", "POST"), separate),
    ("/api/stems/remixes", ("GET", "POST"), remixes),
)
