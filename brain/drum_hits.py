"""How far apart the hits of two songs fall in a blend, measured without a beat tracker.

``snare_lattice.beat_lines`` hears how far a song's beat sits off Mixxx's beat
lines, and a nudge of the incoming song follows from it. A tracker that hears
the beat in the wrong place would then move a blend that was fine, so no song
moves on its word alone. This module lays every hit of a song on one beat, does
the same for the other song, and looks for the distance at which the two
patterns coincide best. ``brain.backbeat_check`` nudges when both agree.

Measured 2026-12-25. Cherry Pie -> Paradise, which Ernest had corrected by ear
with 140 ms: the tracker says 147, the hits say 145. In the 224-song anthology
the tracker heard 15 blends out of line. Of the 11 that hits can judge, they
named the same distance for seven, another one for two, and matched too poorly
to say for two. Only the seven were nudged.

Drums hit on the half beat too, so this cannot tell a beat from half a beat. A
nudge of about half a beat (the other four) is for ``brain.drum_snares`` to
confirm, by how loud the snare is there.
"""
from __future__ import annotations

import subprocess
from functools import lru_cache

import numpy as np

RATE, HOP = 22050, 110                              # one value every 5 ms
STEPS = 240                                         # points on one beat
BANDS = ((30, 200), (200, 1200), (1200, 8000))      # kick, snare body, snare top and hats count alike
LEAST_SECONDS = 4.0
# Two patterns that match less than this at their best have too little in common to measure by.
LEAST_MATCH = 0.5


@lru_cache(maxsize=512)
def over_a_beat(track_id: str, *, bpm: float, first_beat_seconds: float, start_beat: int, beats: int,
                per_beat: int = 1) -> np.ndarray | None:
    """How hard the song hits at each of ``STEPS`` points of its beat, over one stretch of its grid.

    ``per_beat`` is how many grid beats make one musical beat: 2 on a grid that
    counts twice. None when there is no sound to measure.
    """
    import librosa

    beat = per_beat * 60.0 / float(bpm)
    begins = float(first_beat_seconds) + int(start_beat) * 60.0 / float(bpm)
    start = max(0.0, begins - 0.5)
    try:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{start:.4f}", "-t", f"{int(beats) * 60.0 / float(bpm) + 1.0:.3f}",
             "-i", str(track_id), "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
            check=True, capture_output=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    sound = np.frombuffer(raw, dtype=np.float32)
    if len(sound) < LEAST_SECONDS * RATE:
        return None
    levels = np.abs(librosa.stft(sound, n_fft=512, hop_length=HOP))
    pitch = librosa.fft_frequencies(sr=RATE, n_fft=512)
    hits = np.zeros(levels.shape[1])
    for low, high in BANDS:
        band = np.log1p(50.0 * levels[(pitch >= low) & (pitch < high)].mean(0))
        rise = np.maximum(0.0, np.diff(band, prepend=band[0]))
        hits += rise / (rise.std() + 1e-9)
    points = max(8, int(beat * RATE / HOP))
    where = ((start + np.arange(len(hits)) * HOP / RATE - begins) % beat / beat * points).astype(int) % points
    pattern = np.bincount(where, hits, points) / np.maximum(1, np.bincount(where, minlength=points))
    window = np.hanning(7) / np.hanning(7).sum()
    pattern = np.convolve(np.r_[pattern[-3:], pattern, pattern[:3]], window, "valid")
    pattern = np.interp(np.arange(STEPS) / STEPS * points, np.arange(points + 1), np.r_[pattern, pattern[0]])
    return (pattern - pattern.mean()) / (pattern.std() + 1e-9)


def distance_ms(outgoing, incoming, *, beat_ms: float) -> float | None:
    """How much earlier the incoming song must play for its hits to fall on the outgoing song's.

    Negative means later. At most half a beat either way, and None when either
    song has no sound here or the two patterns do not match anywhere.
    """
    if outgoing is None or incoming is None:
        return None
    match = [float(np.mean(outgoing * np.roll(incoming, -step))) for step in range(STEPS)]
    best = int(np.argmax(match))
    if match[best] < LEAST_MATCH:
        return None
    return ((best / STEPS + 0.5) % 1.0 - 0.5) * float(beat_ms)
