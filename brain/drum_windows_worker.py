# /// script
# requires-python = ">=3.13"
# dependencies = ["demucs==4.1.0", "numpy", "scipy"]
# ///
"""Separate the drums of short windows and print how loud they are on every beat.

This file runs in its own uv environment (`uv run --script`), like
brain/stem_separate_worker.py, so PyTorch and Demucs never enter claw-dj's base
install. It imports nothing from the repo. brain.drum_snares starts it and
keeps what it prints.

    uv run --script brain/drum_windows_worker.py < windows.json

The input is a JSON list of windows: {"key", "track_id", "bpm",
"first_beat_seconds", "start_beat", "beats"}. For each one a JSON line comes
back: {"key", "drums_db", "residual_db", "kick", "body", "snap"}, where the
last three hold one level in dB per beat (null where the song has no audio), or
{"key", "error"}. No audio is written anywhere.

CPU only, as in the stem worker: the Apple GPU returns wrong audio.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

RATE = 44100
PAD_SECONDS = 3.0          # sound before and after the window, so the separator has context at its edges
HOP = 220                  # samples: 5 ms
BEFORE_BEAT, AFTER_BEAT = 0.045, 0.085      # a hit may sit this far around its grid line
BANDS = {"kick": (35.0, 110.0), "body": (160.0, 420.0), "snap": (1800.0, 6000.0)}


def decode(path: str, start: float, seconds: float):
    import numpy as np

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{start:.6f}", "-t", f"{seconds:.6f}", "-i", path,
         "-map", "0:a:0", "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).T.copy()


def beat_levels(drums, start: float, window: dict) -> dict[str, list[float | None]]:
    """The strongest 5 ms in each band around every beat of the window, in dB."""
    import numpy as np
    from scipy.signal import butter, sosfiltfilt

    per_second = RATE / HOP        # exact: a rounded hop length would drift by a tenth of a second in a minute
    period = 60.0 / float(window["bpm"])
    levels = {}
    for name, (low, high) in BANDS.items():
        shaped = sosfiltfilt(butter(4, [low, high], btype="band", output="sos", fs=RATE), drums)
        count = len(shaped) // HOP
        loud = np.sqrt((shaped[: count * HOP].reshape(count, HOP) ** 2).mean(1) + 1e-12)
        row: list[float | None] = []
        for index in range(int(window["beats"])):
            at = float(window["first_beat_seconds"]) + (int(window["start_beat"]) + index) * period - start
            first, last = int((at - BEFORE_BEAT) * per_second), int((at + AFTER_BEAT) * per_second)
            inside = first >= 0 and last < count
            row.append(round(float(20 * np.log10(loud[first:last].max() + 1e-6)), 2) if inside else None)
        levels[name] = row
    return levels


def main() -> int:
    windows = json.load(sys.stdin)
    try:
        os.nice(10)        # a live mix in Mixxx comes first
    except OSError:
        pass
    import numpy as np
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model

    torch.set_num_threads(4)
    model = get_model("htdemucs")
    model.eval()
    lane = list(model.sources).index("drums")
    for window in windows:
        try:
            period = 60.0 / float(window["bpm"])
            begins = float(window["first_beat_seconds"]) + int(window["start_beat"]) * period
            start = max(0.0, begins - PAD_SECONDS)
            audio = decode(window["track_id"], start, begins - start + int(window["beats"]) * period + PAD_SECONDS)
            if audio.shape[1] < 4 * RATE:
                raise ValueError("less than four seconds of sound here")
            mix = torch.from_numpy(audio)
            reference = mix.mean(0)
            mean, spread = reference.mean(), reference.std() + 1e-8
            with torch.no_grad():
                parts = apply_model(model, ((mix - mean) / spread)[None], device="cpu", shifts=0, split=True,
                                    overlap=0.25, progress=False)[0]
            parts = (parts * spread + mean).numpy()
            loudness = float(np.sqrt(np.mean(audio ** 2))) + 1e-9
            residual = float(np.sqrt(np.mean((audio - parts.sum(0)) ** 2))) + 1e-9
            drums = parts[lane].mean(0).astype(np.float64)
            print(json.dumps({
                "key": window["key"],
                "drums_db": round(float(20 * np.log10(np.sqrt(np.mean(drums ** 2)) + 1e-9)), 1),
                "residual_db": round(float(20 * np.log10(residual / loudness)), 1),
                **beat_levels(drums, start, window),
            }), flush=True)
        except (subprocess.CalledProcessError, OSError, ValueError, RuntimeError) as error:
            print(json.dumps({"key": window["key"], "error": str(error)[:300]}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
