"""Where the snares sit on a Mixxx beat grid, read from downbeat frames.

``brain.onset_analysis`` asks "do the odd or the even grid beats carry the
snare?". That is the right question only when a grid beat is a musical beat.
A grid that counts twice per beat (a 60 BPM slow jam gridded at 120, an 85 BPM
record gridded at 170) puts a snare on every fourth grid beat, and the odd/even
test then compares on-beats with off-beats. Found 2026-12-23: most of the
R&B seams the odd/even read got wrong had such a grid on one side.

So this module describes the snares as a lattice: every grid index equal to
``residue`` modulo ``modulus``. An ordinary grid gives modulus 2; a grid that
counts twice per beat gives modulus 4. Two lattices can then be compared at a
blend whatever their grids count.

The evidence is the framewise beat and downbeat activations kept by
``brain.downbeat_frames``. Calling beat 3 the downbeat is the tracker's usual
mistake and does no harm here: the snares are on the same grid beats.
"""
from __future__ import annotations

import numpy as np

from brain.downbeat_frames import FPS

# Fewer bars than this in a window says nothing about a pattern.
MIN_BEATS_PER_SLOT = 2
# The model must hear a steady beat on the grid before its bar is believed.
MIN_BEAT_PRESENCE = 0.5
# A read this sure, that agrees with the whole song, is used without a second look.
SURE = 0.8
# Heard beats needed, and how closely they must agree, before a grid is called out of line.
MIN_HEARD_BEATS = 10
STEADY = 0.8


def _sigmoid(values):
    return 1.0 / (1.0 + np.exp(-np.asarray(values, dtype=np.float64)))


def _peak(logits: np.ndarray, seconds: float, reach: int = 2) -> float:
    """Strongest activation within ``reach`` frames (40 ms) of a time."""
    centre = int(round(seconds * FPS))
    low, high = max(0, centre - reach), min(len(logits), centre + reach + 1)
    return float(logits[low:high].max()) if high > low else -20.0


def read(frames, *, bpm: float, first_beat_seconds: float, start_beat: int, beats: int) -> dict | None:
    """The snare lattice heard between two grid beats. None when there are no frames.

    Returns ``{"ok": False, "why": ...}`` when the window has no usable beat,
    otherwise ``{"ok": True, "mult", "residue", "modulus", "confidence",
    "bar_margin", "presence"}``. ``mult`` is grid beats per musical beat.
    """
    if frames is None:
        return None
    beat_logits, down_logits = frames
    period = 60.0 / float(bpm)
    beat_sum, down_sum, count = np.zeros(8), np.zeros(8), np.zeros(8)
    between = []
    for index in range(int(start_beat), int(start_beat) + int(beats)):
        seconds = float(first_beat_seconds) + index * period
        if seconds * FPS >= len(down_logits) - 3:
            break
        if seconds < 0:
            continue
        slot = index % 8
        beat_sum[slot] += _sigmoid(_peak(beat_logits, seconds))
        down_sum[slot] += _sigmoid(_peak(down_logits, seconds))
        count[slot] += 1
        between.append(_sigmoid(_peak(beat_logits, seconds + period / 2.0)))
    if count.min() < MIN_BEATS_PER_SLOT:
        return {"ok": False, "why": "window too short"}
    beat, down = beat_sum / count, down_sum / count
    even, odd = beat[0::2].mean(), beat[1::2].mean()
    presence = float(max(even, odd))
    if presence < MIN_BEAT_PRESENCE:
        return {"ok": False, "why": "no steady beat heard", "presence": round(presence, 2)}
    if float(np.mean(between)) > 0.5 * float(beat.mean()):
        # A beat between our grid beats too: the grid counts half the tempo the model hears.
        return {"ok": False, "why": "the model hears twice the grid tempo", "presence": round(presence, 2)}
    if min(even, odd) >= 0.5 * presence:
        folded = (down[:4] + down[4:]) / 2.0
        phase = int(np.argmax(folded))
        same = folded[phase] + folded[(phase + 2) % 4]
        other = folded[(phase + 1) % 4] + folded[(phase + 3) % 4]
        return {
            "ok": True, "mult": 1, "phase": phase, "residue": (phase + 1) % 2, "modulus": 2,
            "confidence": round(float((same - other) / (same + other + 1e-9)), 3),
            "bar_margin": round(float(folded[phase] - folded[(phase + 2) % 4]), 3),
            "presence": round(presence, 2),
        }
    real = 0 if even > odd else 1
    candidates = [real, real + 2, real + 4, real + 6]
    phase = candidates[int(np.argmax([down[k] for k in candidates]))]
    same = down[phase] + down[(phase + 4) % 8]
    other = down[(phase + 2) % 8] + down[(phase + 6) % 8]
    return {
        "ok": True, "mult": 2, "phase": phase, "residue": (phase + 2) % 4, "modulus": 4,
        "confidence": round(float((same - other) / (same + other + 1e-9)), 3),
        "bar_margin": round(float(down[phase] - down[(phase + 4) % 8]), 3),
        "presence": round(presence, 2),
    }


def beat_lines(frames, *, bpm: float, first_beat_seconds: float, start_beat: int, beats: int) -> dict | None:
    """How far the song's own beat sits from Mixxx's beat lines, between two grid beats.

    ``{"beats", "ms"}``: positive when the song's beat comes after the line.
    Mixxx locks two songs by their lines, so a grid that is out by a third of a
    beat plays the song a third of a beat out, and no whole-beat move repairs
    that. A grid can be half a beat out for a whole song or only for its intro,
    or drift through a song because its tempo is slightly wrong.

    None when there is no steady beat to compare with.
    """
    if frames is None:
        return None
    logits = np.asarray(frames[0], dtype=np.float64)
    period = 60.0 / float(bpm)
    begins = float(first_beat_seconds) + max(0, int(start_beat)) * period - period / 2.0
    low = max(3, int(round(begins * FPS)))
    high = min(len(logits) - 3, int(round((begins + (int(beats) + min(0, int(start_beat))) * period) * FPS)))
    heard = []
    for frame in range(low, high):
        if logits[frame] <= 0.0 or logits[frame] < logits[frame - 3:frame + 4].max():
            continue
        left, here, right = logits[frame - 1:frame + 2]
        curve = left - 2.0 * here + right
        heard.append((frame + (0.5 * (left - right) / curve if curve < 0 else 0.0)) / FPS)
    if len(heard) < MIN_HEARD_BEATS:
        return None
    turns = np.exp(2j * np.pi * (np.asarray(heard) - float(first_beat_seconds)) / period)
    mean = turns.mean()
    if abs(mean) < STEADY:
        return None
    offset = float(np.angle(mean) / (2.0 * np.pi))
    return {"beats": offset, "ms": round(offset * period * 1000.0, 1), "steady": round(float(abs(mean)), 3), "heard": len(heard)}


def settled(window: dict | None, song: dict | None) -> bool:
    """A window read is trusted when it is sure and the whole song says the same.

    The two reads this rule refused on the 2026-12-23 ear set were the two the
    window read alone got wrong: an intro that is heard at a different tempo
    from the rest of its song.
    """
    if not (window and song and window.get("ok") and song.get("ok")):
        return False
    return (
        window["mult"] == song["mult"]
        and window["residue"] == song["residue"]
        and float(window["confidence"]) >= SURE
    )


def grid_ratio(outgoing_bpm: float, incoming_bpm: float) -> float:
    """Incoming grid beats per outgoing grid beat once the decks are synced: 0.5, 1 or 2."""
    raw = float(incoming_bpm) / float(outgoing_bpm)
    if 1.8 <= raw <= 2.2:
        return 2.0
    if 1 / 2.2 <= raw <= 1 / 1.8:
        return 0.5
    return 1.0


def same_level(outgoing: dict, incoming: dict, ratio: float) -> bool:
    """Both songs must be heard at the same musical beat once they are synced.

    A grid that counts twice per beat has to be read as such (``mult`` 2). When
    the model instead takes the fast grid for the beat, or hears one song in
    half time against the other, the two lattices describe different things
    and comparing them is a guess: both misses on the 2026-12-23 ear set were
    of this kind.
    """
    return float(outgoing["mult"]) * float(ratio) == float(incoming["mult"])


def seam_offset(outgoing: dict | None, incoming: dict | None, *, anchor_beat: int,
                cue_beat: int, ratio: float = 1.0) -> float | None:
    """How far the incoming snares land from the outgoing snares, in musical beats.

    0 = together. 1 = one beat apart (snare on kick). 0.5 or 1.5 = half a beat.
    ``cue_beat`` is the incoming grid beat that starts on ``anchor_beat``,
    including any planned one-beat jump. None when either side has no read.
    """
    if not (outgoing and incoming and outgoing.get("ok") and incoming.get("ok")):
        return None
    if not same_level(outgoing, incoming, ratio):
        return None
    # Count both grids in the finer one's beats.
    out_unit, in_unit = (2, 1) if ratio == 2.0 else (1, 2) if ratio == 0.5 else (1, 1)
    out_period, in_period = out_unit * outgoing["modulus"], in_unit * incoming["modulus"]
    out_at = (out_unit * (outgoing["residue"] - int(anchor_beat))) % out_period
    in_at = (in_unit * (incoming["residue"] - int(cue_beat))) % in_period
    period = min(out_period, in_period)  # compare on the denser snare lattice
    return float((in_at - out_at) % period) / (period / 2.0)
