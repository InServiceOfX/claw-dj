"""One line per blend of a live run, kept so a blend that sounded wrong can be
looked up afterwards.

Until 2026-12-23 a run left nothing behind but terminal scrollback, so "that
transition was off by a count" could not be told apart: was the plan wrong, or
did the run not do what the plan said? Each line here records what was
planned, where the incoming song was parked, and which beat it came in on.

The log is personal run data. It lives beside the plans under ``brain/data``
(ignored by Git), or wherever ``CLAWDJ_RUN_LOG_DIR`` points. ``CLAWDJ_RUN_LOG=off``
turns it off. Writing never raises into a live mix.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path


class RunLog:
    def __init__(self, path: Path | None) -> None:
        self.path = path
        self._announced = False

    def write(self, record: dict) -> None:
        if self.path is None:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            line = json.dumps({"at": round(time.time(), 3), **record}, ensure_ascii=False, default=str)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
            if not self._announced:
                self._announced = True
                print(f"  (run log: {self.path})")
        except Exception as error:  # a full disk or a missing volume must not stop the music
            if not self._announced:
                self._announced = True
                print(f"  (run log unavailable: {error})")
            self.path = None


def open_run_log(plan: dict, *, directory: Path | None = None, now: float | None = None) -> RunLog:
    """A log for one live run. Nothing is created until the first line is written."""
    if (os.environ.get("CLAWDJ_RUN_LOG") or "").strip().lower() == "off":
        return RunLog(None)
    if directory is None:
        override = os.environ.get("CLAWDJ_RUN_LOG_DIR")
        if override:
            directory = Path(override).expanduser()
        else:
            from brain import plan_paths

            directory = plan_paths.DATA_DIR / "runs"
    slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in str(plan.get("plan_slug") or "mix"))[:60]
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(time.time() if now is None else now))
    return RunLog(Path(directory) / f"mix-{stamp}-{slug}.jsonl")
