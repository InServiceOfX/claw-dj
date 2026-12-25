"""Structural ordered-group constraints for mix ordering."""
from __future__ import annotations

from dataclasses import replace
from itertools import combinations, islice, permutations

from brain import bunch_store, plan_bunch_activation
from brain.plan_types import OrderConstraints

# Enough arrangements for seven songs; a longer list is tried in part.
MAX_ARRANGEMENTS = 5040


class ConstraintViolation(ValueError):
    pass


def from_activations(slug: str) -> OrderConstraints:
    groups, regions, notes = [], [], []
    for item in plan_bunch_activation.list_active(slug):
        try:
            bunch = bunch_store.get(item["bunch_id"])
        except KeyError:
            continue
        members = tuple(item.get("track_ids") or bunch.track_ids)
        if bunch.archived or len(members) < 2:
            continue
        groups.append(members)
        if item.get("region"):
            regions.append({"ids": list(members), "where": item["region"]})
        notes.append(f"active bunch: {bunch.label}")
    return OrderConstraints(groups=tuple(groups), regions=tuple(regions), notes=tuple(notes))


def _linked(chains: list[list[str]], arrangement: tuple[str, ...]) -> list[list[str]] | None:
    """The chains with these songs one after the other, or None where another song
    is already tied to that side of one of them."""
    result = [list(chain) for chain in chains]
    for left, right in zip(arrangement, arrangement[1:]):
        before = next((chain for chain in result if left in chain), None) or [left]
        after = next((chain for chain in result if right in chain), None) or [right]
        if before is after:
            if before.index(right) != before.index(left) + 1:
                return None
            continue
        if before[-1] != left or after[0] != right:
            return None
        result = [chain for chain in result if chain is not before and chain is not after] + [before + after]
    return result


def _place_together(chains: list[list[str]], ids: list[str], *, ordered: bool) -> tuple[list[list[str]], list[str]]:
    """Link as many of `ids` as fit: (chains, the songs that stayed out)."""
    for size in range(len(ids), 1, -1):
        for chosen in combinations(ids, size):
            for arrangement in [chosen] if ordered else islice(permutations(chosen), MAX_ARRANGEMENTS):
                if (linked := _linked(chains, arrangement)) is not None:
                    return linked, [track_id for track_id in ids if track_id not in chosen]
    return chains, list(ids)


def with_dj_notes(slug: str, rows: list[dict], constraints: OrderConstraints) -> OrderConstraints:
    """Add the order notes this library has taken on (`dj_notes/`, `[[order]]`).

    A bunch activated for this mix comes first: a note is linked to it where that
    fits and is left out, and reported, where it does not. An order note switched
    off for this mix is skipped.
    """
    from brain import note_files, shared_notes

    off = plan_bunch_activation.disabled_ids(slug)
    chains = [list(group) for group in constraints.groups]
    regions, said = list(constraints.regions), list(constraints.notes)

    for order in shared_notes.added_orders():
        if order.only_in and slug not in order.only_in:
            continue
        ids, absent = note_files.songs_here(order, rows)
        if not ids or (len(ids) < 2 and not order.place):
            if ids:
                said.append(f"DJ note waits: {' + '.join(ids.values())} belongs with {' + '.join(absent)}, not in this mix")
            continue
        titles = " + ".join(ids.values())
        if order.key in off:
            said.append(f"DJ note switched off for this mix: {titles}")
        elif order.place:
            regions.append({"ids": list(ids), "where": order.place})
            said.append(f"DJ note: {titles} {order.place.replace('_', ' ')}")
        else:
            chains, left_out = _place_together(chains, list(ids), ordered=order.ordered)
            together = [title for track_id, title in ids.items() if track_id not in left_out]
            if together:
                said.append(f"DJ note: {' + '.join(together)} together")
            if left_out:
                said.append(f"DJ note not followed: {' + '.join(ids[i] for i in left_out)} is tied to another song here")
    return replace(constraints, groups=tuple(tuple(chain) for chain in chains), regions=tuple(regions), notes=tuple(said))


def merge_groups(pairs: list[tuple[str, str]]) -> list[list[str]]:
    groups: list[list[str]] = []
    for left, right in pairs:
        matches = [g for g in groups if left in g or right in g]
        if not matches:
            groups.append([left, right])
            continue
        merged = []
        for group in matches:
            for value in group:
                if value not in merged:
                    merged.append(value)
            groups.remove(group)
        for value in (left, right):
            if value not in merged:
                merged.append(value)
        groups.append(merged)
    return groups


def contract(rows: list[dict], groups: list[list[str]]) -> tuple[list[dict], dict]:
    by_id = {row["track_id"]: row for row in rows}
    claimed: set[str] = set()
    table = {}
    replacements = {}
    for index, group in enumerate(groups):
        present = [track_id for track_id in group if track_id in by_id]
        if len(present) < 2:
            continue
        overlap = claimed.intersection(present)
        if overlap:
            raise ConstraintViolation(f"overlapping groups: {sorted(overlap)}")
        claimed.update(present)
        pseudo = f"__bunch__{index}"
        head, tail = by_id[present[0]], by_id[present[-1]]
        row = dict(head)
        row["track_id"] = pseudo
        row["_bunch_entry"] = head
        row["_bunch_exit"] = tail
        table[pseudo] = present
        replacements[present[0]] = row
    result = []
    for row in rows:
        track_id = row["track_id"]
        if track_id in replacements:
            result.append(replacements[track_id])
        elif track_id not in claimed:
            result.append(row)
    return result, table


def expand(order: list[str], table: dict) -> list[str]:
    result = []
    for track_id in order:
        if track_id.startswith("__bunch__") and track_id not in table:
            raise ConstraintViolation(f"unknown pseudo id: {track_id}")
        result.extend(table.get(track_id, [track_id]))
    return result


def assert_intact(order: list[str], groups) -> None:
    if len(order) != len(set(order)):
        raise ConstraintViolation("order contains duplicate tracks")
    for group in groups:
        present = [item for item in group if item in order]
        if len(present) < 2:
            continue
        start = order.index(present[0])
        if order[start:start + len(present)] != present:
            raise ConstraintViolation(f"ordered bunch is not intact: {present}")
