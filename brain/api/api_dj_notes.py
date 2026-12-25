"""The versioned DJ notes (`dj_notes/`) for the Curate page.

GET  /api/dj-notes          every note with its state in this library, and whether it
                            concerns the songs of the open mix (or of ?plan=). Read-only.
POST /api/dj-notes/add      {keys?, plan?}: add these notes, or every new and changed one
POST /api/dj-notes/remove   {keys, plan?}: take notes out of the library again
POST /api/dj-notes/order    {plan, key, enabled}: follow an order note in this mix, or not

Each answer is the whole report, so the page never shows a state it guessed.
"""
from __future__ import annotations

from dataclasses import asdict

from brain import note_files, plan_bunch_activation, plan_store, shared_notes
from brain.api.common import ApiError, finish, read_ids, require_plan, track_rows


def _report(slug: str | None = None) -> dict:
    if not slug and (active := plan_store.get_active()):
        slug = active.slug
    report = shared_notes.status()
    rows, off, behind = [], set(), 0
    if slug:
        paths = require_plan(slug)
        rows = track_rows(read_ids(paths.selection))
        off = plan_bunch_activation.disabled_ids(slug)
        if paths.mix_plan.exists():
            behind = shared_notes.added_since(paths.mix_plan.stat().st_mtime, [row["track_id"] for row in rows])
    ids = {row["track_id"] for row in rows}
    orders = {order.key: order for order in note_files.load().orders}
    items = []
    for item in report.items:
        entry = asdict(item)
        if item.kind == "order":
            order = orders[item.key]
            here, absent = note_files.songs_here(order, rows)
            in_set = bool(here) and (not order.only_in or slug in order.only_in)
            entry.update(in_set=in_set, waits_for=absent if in_set else [], followed=item.key not in off)
        else:
            entry["in_set"] = any(song.track_id in ids for song in item.songs)
        items.append(entry)
    return {"plan": slug, "counts": report.counts, "items": items, "problems": report.problems, "behind": behind}


def _keys(body: dict, *, needed: bool) -> list[str] | None:
    keys = body.get("keys")
    if keys is None and not needed:
        return None
    if not isinstance(keys, list) or not keys or not all(isinstance(key, str) for key in keys):
        raise ApiError(400, "keys_required", "choose one or more notes", field="keys")
    return keys


def _changed(app, body: dict, touched: list) -> tuple:
    if touched:
        app.reload()  # the editor keeps every song's note in memory
    return finish({**_report(body.get("plan")), "touched": [item.label for item in touched]})


def show(app, params, method, body, query, headers=None):
    return finish(_report((query.get("plan") or [None])[0]))


def add(app, params, method, body, query, headers=None):
    return _changed(app, body, shared_notes.add(_keys(body, needed=False)))


def remove(app, params, method, body, query, headers=None):
    return _changed(app, body, shared_notes.remove(_keys(body, needed=True)))


def order(app, params, method, body, query, headers=None):
    slug, key = str(body.get("plan") or ""), str(body.get("key") or "")
    require_plan(slug)
    if key not in {item.key for item in note_files.load().orders}:
        raise ApiError(404, "note_not_found", "that order note is not in dj_notes/", key=key)
    plan_bunch_activation.set_order_note(slug, key, bool(body.get("enabled")))
    return finish(_report(slug))


ROUTES = (
    ("/api/dj-notes", ("GET",), show),
    ("/api/dj-notes/add", ("POST",), add),
    ("/api/dj-notes/remove", ("POST",), remove),
    ("/api/dj-notes/order", ("POST",), order),
)
