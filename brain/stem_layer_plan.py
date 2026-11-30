"""Measure and plan one vocal-over-instrumental layer (two decks, live).

An acapella has no drums, so its backbeat cannot be read from its own audio.
Its vocal take is the same one heard on the full mix of the same song, so we
cross-correlate the two vocal-band onset envelopes. The offset transfers the
full mix's measured snare timing and tempo onto the acapella. That makes
snare-on-2-and-4 exact on both sides. Which snare cycle holds count 1 is
still not measurable (brain.onset_analysis.bar_count_guessed, detector
agreed with Ernest on 9 of 14). So count 1 is labeled "guessed" and the
alternative is a whole snare cycle (2 beats), never a 1-beat shift, which
would put a snare on 1 and 3.

Everything here is read-only analysis of the original files (nothing is
rendered). hands.stem_layer performs the plan live in Mixxx.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from contextlib import closing
from pathlib import Path
from typing import Any

import numpy as np

from brain import library_index
from brain.library import DEFAULT_CRATE_CACHE
from brain.stems import classify_track, core_title, is_clean_version

CACHE_PATH = DEFAULT_CRATE_CACHE.parent / "stem_layers.json"
ANALYSIS_SR = 11025
HOP = 110                      # about 10 ms per envelope frame at 11025 Hz
VOICE_BAND_HZ = (300.0, 3400.0)
MIN_ALIGN_CONFIDENCE = 1.6     # peak over the best rival peak (>0.5 s away)
MAX_HALF_DISAGREEMENT_S = 0.02 # first and second halves must give one offset
SPEED_SEARCH = 0.015           # an acapella cut from another pressing can run this far off its full mix's speed
SPEED_STEP = 0.00025
MIN_SPEED_GAIN = 1.5           # the match at the found speed must be this much stronger than at equal speed
TOLERANCE_MS = 30.0            # same start guard as the measured backbeat path
DEFAULT_LEAD_BARS = 8          # instrumental alone before the vocal comes in
PREROLL_BEATS = 4              # vocal deck starts one bar early, in its silence
# Ear-first levels. Mixxx ReplayGain is on in Ernest's mixxx.cfg, so analyzed
# tracks already play at a common loudness; these keep the voice in front.
BED_PREGAIN = 0.8              # about -2 dB under the vocal
BED_MID_INSTRUMENTAL = 0.8     # leave room for the voice
BED_MID_FULL_MIX = 0.35        # push the bed's own singer back (same as the runner)
BED_HIGH_FULL_MIX = 0.7
ENDINGS = ("fade_after_vocal", "play_out")
TEMPO_MODES = ("match_vocal", "match_instrumental", "compromise")
VOCAL_LEVEL_DB_RANGE = (-24.0, 12.0)   # an explicit vocal level against the instrumental
WARN_MOVEMENT_PERCENT = 8.0    # a deck moved further than this sounds processed, keylock or not;
                               # it is a warning for the DJ to weigh, never a refusal


class LayerPlanError(ValueError):
    pass


# --------------------------------------------------------------------------
# library lookups


def library_row(track_id: str, index_path: Path | None = None) -> dict[str, Any]:
    with closing(library_index.connect(index_path or library_index.current_index_path())) as db:
        row = db.execute(
            "SELECT track_id, title, artist, album, duration_seconds, bpm, key, dj_notes "
            "FROM tracks WHERE track_id = ? AND available = 1",
            (track_id,),
        ).fetchone()
    if row is None:
        raise LayerPlanError(f"not an available library track: {track_id}")
    return dict(row)


def _artist_tokens(artist: str) -> set[str]:
    stop = {"feat", "ft", "featuring", "with", "and", "the", "x", "vs"}
    return {w for w in re.findall(r"[a-z0-9]+", (artist or "").lower()) if w not in stop and len(w) > 1}


def find_siblings(vocal: dict, index_path: Path | None = None) -> list[dict[str, Any]]:
    """Full mixes of the same song (same core title, overlapping artist).

    Explicit/album versions first: a clean edit mutes words, which weakens
    the alignment, and Ernest prefers the dirty vocal anyway.
    """
    wanted = core_title(vocal.get("title") or "")
    if not wanted:
        return []
    first = wanted.split()[0]
    artists = _artist_tokens(vocal.get("artist") or "")
    with closing(library_index.connect(index_path or library_index.current_index_path())) as db:
        rows = db.execute(
            "SELECT track_id, title, artist, album, duration_seconds, bpm, key, dj_notes FROM tracks "
            "WHERE available = 1 AND lower(title) LIKE ?",
            (f"%{first}%",),
        ).fetchall()
    found = []
    for row in map(dict, rows):
        if row["track_id"] == vocal["track_id"] or core_title(row["title"]) != wanted:
            continue
        if artists and not (artists & _artist_tokens(row["artist"])):
            continue
        if classify_track(row["title"], row["track_id"], row.get("dj_notes") or "", row.get("album") or "")["kind"] != "full_mix":
            continue
        found.append(row)
    found.sort(key=lambda r: (is_clean_version(r["title"]), r["track_id"]))
    return found


# --------------------------------------------------------------------------
# audio measurements (pure numpy on decoded audio, so tests can feed signals)


def load_mono(path: str, *, sr: int = ANALYSIS_SR) -> np.ndarray:
    import librosa

    y, _ = librosa.load(path, sr=sr, mono=True)
    return y.astype(np.float32)


def voice_onset_envelope(y: np.ndarray, *, sr: int = ANALYSIS_SR, hop: int = HOP) -> np.ndarray:
    """Positive spectral flux in the voice band, one value per hop."""
    from scipy.signal import stft

    _, _, spectrum = stft(y, fs=sr, nperseg=512, noverlap=512 - hop, boundary=None, padded=False)
    freqs = np.fft.rfftfreq(512, 1 / sr)
    band = np.abs(spectrum[(freqs >= VOICE_BAND_HZ[0]) & (freqs <= VOICE_BAND_HZ[1])])
    band = np.log1p(100.0 * band)
    flux = np.maximum(0.0, np.diff(band, axis=1, prepend=band[:, :1])).sum(axis=0)
    flux -= flux.mean()
    return flux / (flux.std() + 1e-9)


def _xcorr(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Full cross-correlation; index k <-> lag (k - (len(b) - 1)) of a against b."""
    n = len(a) + len(b) - 1
    size = 1 << (n - 1).bit_length()
    spectrum = np.fft.rfft(a, size) * np.conj(np.fft.rfft(b, size))
    full = np.fft.irfft(spectrum, size)
    # irfft of A*conj(B) gives circular lags; unwrap to linear order
    return np.concatenate([full[-(len(b) - 1):], full[: len(a)]]) if len(b) > 1 else full[: len(a)]


def align_offset(vocal_env: np.ndarray, full_env: np.ndarray, *, frame_seconds: float) -> dict[str, float]:
    """Offset (seconds) with full_time = vocal_time + offset, and confidence."""
    corr = _xcorr(full_env, vocal_env)
    lags = np.arange(-(len(vocal_env) - 1), len(full_env))
    best = int(np.argmax(corr))
    guard = max(1, int(round(0.5 / frame_seconds)))
    rival_mask = np.abs(lags - lags[best]) > guard
    floor = float(np.median(corr))
    rival = float(np.max(corr[rival_mask])) if rival_mask.any() else floor
    peak = float(corr[best])
    confidence = (peak - floor) / max(rival - floor, 1e-9)
    # parabolic refinement
    shift = 0.0
    if 0 < best < len(corr) - 1:
        left, mid, right = corr[best - 1], corr[best], corr[best + 1]
        denom = left - 2 * mid + right
        if denom < 0:
            shift = 0.5 * (left - right) / denom
    return {"offset_seconds": float((lags[best] + shift) * frame_seconds), "confidence": float(confidence)}


def _stretched(envelope: np.ndarray, ratio: float) -> np.ndarray:
    """The envelope re-timed so that its time t sits at t * ratio."""
    count = max(2, int(len(envelope) * ratio))
    return np.interp(np.arange(count) / ratio, np.arange(len(envelope)), envelope)


def _check_alignment(v_env: np.ndarray, f_env: np.ndarray, frame: float) -> dict[str, Any]:
    """Whole-file offset, and how far the two halves disagree (signed, second minus first)."""
    whole = align_offset(v_env, f_env, frame_seconds=frame)
    half = len(v_env) // 2
    first = align_offset(v_env[:half], f_env, frame_seconds=frame)
    second = align_offset(v_env[half:], f_env, frame_seconds=frame)
    return {**whole, "half_shift": second["offset_seconds"] - half * frame - first["offset_seconds"],
            "half_seconds": half * frame}


def find_speed_ratio(v_env: np.ndarray, f_env: np.ndarray) -> tuple[float, float]:
    """(ratio, gain): the speed at which the vocal's envelope matches the full mix's best.

    full_time = vocal_time * ratio + offset. The same take pressed or ripped at
    another speed smears a whole-file match (0.4% over four minutes is a second),
    so the height of the correlation peak is compared across a small range of
    speeds. `gain` is the best peak over the peak at equal speed.
    """
    ratios = np.arange(1.0 - SPEED_SEARCH, 1.0 + SPEED_SEARCH + SPEED_STEP / 2, SPEED_STEP)
    peaks = np.array([float(np.max(_xcorr(f_env, _stretched(v_env, float(r))))) for r in ratios])
    best = int(np.argmax(peaks))
    ratio = float(ratios[best])
    if 0 < best < len(ratios) - 1:
        left, mid, right = peaks[best - 1], peaks[best], peaks[best + 1]
        denom = left - 2 * mid + right
        if denom < 0:
            ratio += float(0.5 * (left - right) / denom) * SPEED_STEP
    level = float(np.max(_xcorr(f_env, v_env)))
    return ratio, float(peaks[best] / max(level, 1e-9))


def align_to_sibling(vocal_y: np.ndarray, full_y: np.ndarray, *, sr: int = ANALYSIS_SR) -> dict[str, Any]:
    """Whole-file offset plus a check that both halves agree (same tempo, no edit).

    When the two do not line up at equal speed, the vocal is tried at a slightly
    different speed (`speed_ratio`: full_time = vocal_time * speed_ratio + offset).
    It is used only if that match is clearly stronger and both halves then agree.
    """
    frame = HOP / sr
    v_env, f_env = voice_onset_envelope(vocal_y, sr=sr), voice_onset_envelope(full_y, sr=sr)

    def result(check: dict, ratio: float) -> dict[str, Any]:
        disagreement = abs(check["half_shift"])
        usable = check["confidence"] >= MIN_ALIGN_CONFIDENCE and disagreement <= MAX_HALF_DISAGREEMENT_S
        return {"offset_seconds": round(check["offset_seconds"], 4), "confidence": round(check["confidence"], 3),
                "half_disagreement_ms": round(disagreement * 1000, 1), "usable": bool(usable),
                "speed_ratio": round(ratio, 6)}

    plain = result(_check_alignment(v_env, f_env, frame), 1.0)
    if plain["usable"]:
        return plain
    ratio, gain = find_speed_ratio(v_env, f_env)
    if gain < MIN_SPEED_GAIN or abs(ratio - 1.0) < SPEED_STEP:
        return plain
    best = None
    for _ in range(4):       # the halves' leftover disagreement is the remaining speed error
        check = _check_alignment(_stretched(v_env, ratio), f_env, frame)
        candidate = result(check, ratio)
        if best is None or candidate["half_disagreement_ms"] < best["half_disagreement_ms"]:
            best = candidate
        if abs(check["half_shift"]) > 1.0:        # a half matched somewhere else entirely
            break
        step = check["half_shift"] / max(check["half_seconds"], 1e-9)
        if abs(step) < 2e-5:
            break
        ratio *= 1.0 + step
    return best if best and best["usable"] else plain


def rms_db_frames(y: np.ndarray, *, sr: int = ANALYSIS_SR, frame_seconds: float = 0.05) -> list[float]:
    frame = max(1, int(sr * frame_seconds))
    count = len(y) // frame
    rms = np.sqrt(np.mean(y[: count * frame].reshape(count, frame) ** 2, axis=1) + 1e-12)
    return [round(float(v), 1) for v in 20 * np.log10(rms)]


def vocal_span(rms_db: list[float], *, start_seconds: float = 0.0, end_seconds: float | None = None,
               frame_seconds: float = 0.05) -> dict[str, float]:
    """First and last sustained vocal sound (seconds) inside [start, end]."""
    db = np.asarray(rms_db, dtype=float)
    if len(db) < 3:
        raise LayerPlanError("vocal file is too short to measure")
    lo = max(0, int(start_seconds / frame_seconds))
    hi = len(db) if end_seconds is None else min(len(db), int(end_seconds / frame_seconds) + 1)
    if hi - lo < 3:
        raise LayerPlanError("the chosen vocal section is too short")
    threshold = max(float(np.max(db)) - 30.0, -45.0)
    window = db[lo:hi] >= threshold
    run = np.convolve(window.astype(int), np.ones(3, dtype=int), mode="valid") == 3
    hits = np.flatnonzero(run)
    if not len(hits):
        raise LayerPlanError("no sustained vocal found in the chosen section")
    return {"first_seconds": round(float((lo + hits[0]) * frame_seconds), 3),
            "last_seconds": round(float((lo + hits[-1] + 3) * frame_seconds), 3)}


def refine_tempo(envelope: np.ndarray, *, frame_seconds: float, coarse_bpm: float,
                 span: float = 0.03, step: float = 0.004) -> float:
    """Tempo to a few thousandths of a BPM: the peak of the onset envelope's
    spectrum near `coarse_bpm`, over the whole file (phase-independent).
    A long layer drifts audibly with a 0.1% tempo error, so a rough tag BPM
    is not enough.
    """
    env = np.asarray(envelope, dtype=float)
    env = env - env.mean()
    times = np.arange(len(env)) * frame_seconds
    candidates = np.arange(coarse_bpm * (1 - span), coarse_bpm * (1 + span), coarse_bpm * step / 100)
    power = np.empty(len(candidates))
    for start in range(0, len(candidates), 64):
        chunk = candidates[start:start + 64]
        phases = np.exp(-2j * np.pi * np.outer(chunk / 60.0, times))
        power[start:start + 64] = np.abs(phases @ env)
    best = int(np.argmax(power))
    shift = 0.0
    if 0 < best < len(power) - 1:
        left, mid, right = power[best - 1], power[best], power[best + 1]
        denom = left - 2 * mid + right
        if denom < 0:
            shift = 0.5 * (left - right) / denom
    return float(candidates[best] + shift * (candidates[1] - candidates[0]))


def estimate_tempo(y: np.ndarray, *, sr: int = ANALYSIS_SR, prior_bpm: float | None = None) -> float:
    """Precise tempo of a drummed recording (an instrumental or a full mix)."""
    import librosa

    envelope = librosa.onset.onset_strength(y=y, sr=sr, hop_length=HOP)
    frame = HOP / sr
    if prior_bpm:
        coarse = float(prior_bpm)
    else:
        coarse = float(np.atleast_1d(librosa.feature.tempo(onset_envelope=envelope, sr=sr, hop_length=HOP))[0])
    # real beats, not eighth notes: the snare must fall on every other beat
    while coarse >= 140:
        coarse /= 2
    while coarse < 65:
        coarse *= 2
    return round(refine_tempo(envelope, frame_seconds=frame, coarse_bpm=coarse), 4)


def gated_loudness_db(y: np.ndarray, *, sr: int = ANALYSIS_SR) -> float:
    """Mean energy of the frames within 20 dB of the loudest (silences excluded)."""
    frame = max(1, int(sr * 0.4))
    count = len(y) // frame
    if not count:
        return -70.0
    energy = np.mean(y[: count * frame].reshape(count, frame) ** 2, axis=1) + 1e-12
    db = 10 * np.log10(energy)
    kept = energy[db >= float(np.max(db)) - 20.0]
    return round(float(10 * np.log10(np.mean(kept))), 2)


# --------------------------------------------------------------------------
# beat maps: where every beat really falls, in source seconds


class BeatMap:
    """Beat times of one recording (source seconds), possibly unevenly spaced.

    Live-drummed and tape-era records drift (Wham! "Careless Whisper
    (Instrumental)" wanders about +/-200 ms around any fixed tempo), so a
    constant grid cannot hold a long layer. Index k is a beat; `snare_parity`
    is the index parity the snare falls on (k % 2), or None if unmeasured.
    """

    def __init__(self, beats, snare_parity: int | None = None) -> None:
        self.beats = np.asarray(beats, dtype=float)
        if len(self.beats) < 8 or np.any(np.diff(self.beats) <= 0):
            raise LayerPlanError("a beat map needs at least 8 increasing beats")
        self.snare_parity = snare_parity
        self._index = np.arange(len(self.beats), dtype=float)

    def index_at(self, seconds: float) -> float:
        """Fractional beat index at a source time (linear past either end)."""
        b = self.beats
        if seconds < b[0]:
            return (seconds - b[0]) / (b[1] - b[0])
        if seconds > b[-1]:
            return len(b) - 1 + (seconds - b[-1]) / (b[-1] - b[-2])
        return float(np.interp(seconds, b, self._index))

    def time_at(self, index: float) -> float:
        b = self.beats
        if index < 0:
            return float(b[0] + index * (b[1] - b[0]))
        if index > len(b) - 1:
            return float(b[-1] + (index - len(b) + 1) * (b[-1] - b[-2]))
        return float(np.interp(index, self._index, b))

    def period_at(self, index: float) -> float:
        i = int(min(max(0, math.floor(index)), len(self.beats) - 2))
        return float(self.beats[i + 1] - self.beats[i])

    def kick_index_at_or_after(self, seconds: float) -> int:
        """First beat at or after `seconds` that is NOT a snare (count 1 or 3)."""
        k = max(0, math.ceil(self.index_at(seconds) - 1e-6))
        if self.snare_parity is not None and k % 2 == self.snare_parity:
            k += 1
        return k

    def to_dict(self) -> dict:
        return {"beats": [round(float(t), 4) for t in self.beats], "snare_parity": self.snare_parity}

    @classmethod
    def from_dict(cls, data: dict) -> "BeatMap":
        return cls(data["beats"], data.get("snare_parity"))

    def shifted(self, offset_seconds: float, duration: float, speed_ratio: float = 1.0) -> "BeatMap":
        """The same beats in another file's time ((t - offset) / speed_ratio), inside [0, duration]."""
        times = (self.beats - offset_seconds) / speed_ratio
        keep = np.flatnonzero((times >= 0) & (times <= duration))
        if len(keep) < 8:
            raise LayerPlanError("the full mix and the vocal share too few beats")
        first = int(keep[0])
        parity = None if self.snare_parity is None else (self.snare_parity - first) % 2
        return BeatMap(times[keep], parity)


def phase_track(envelope: np.ndarray, *, frame_seconds: float, bpm: float,
                window_seconds: float = 12.0, hop_seconds: float = 3.0) -> dict[str, np.ndarray]:
    """Beat phase of the onset envelope in sliding windows (phase-of-fundamental)."""
    env = np.asarray(envelope, dtype=float)
    times = np.arange(len(env)) * frame_seconds
    period = 60.0 / bpm
    centers, phases, strengths = [], [], []
    for start in np.arange(0.0, max(0.0, times[-1] - window_seconds) + 1e-9, hop_seconds):
        mask = (times >= start) & (times < start + window_seconds)
        e = env[mask] - env[mask].mean()
        z = np.sum(e * np.exp(-2j * np.pi * times[mask] / period))
        centers.append(start + window_seconds / 2)
        phases.append((-np.angle(z) / (2 * np.pi) * period) % period)
        strengths.append(abs(z) / (np.sum(np.abs(e)) + 1e-12))
    centers, phases, strengths = map(np.asarray, (centers, phases, strengths))
    unwrapped = np.unwrap(phases * 2 * np.pi / period) * period / (2 * np.pi)
    return {"centers": centers, "phases": unwrapped, "strengths": strengths}


def build_beat_map(envelope: np.ndarray, *, frame_seconds: float, bpm: float, duration: float) -> tuple[BeatMap, dict]:
    """Beats from a phase track: t_k = phase(t_k) + k * period, solved per beat.

    Windows whose beat is weak (a breakdown, an intro pad) are dropped and the
    drift is interpolated across them.
    """
    track = phase_track(envelope, frame_seconds=frame_seconds, bpm=bpm)
    strong = track["strengths"] >= 0.5 * float(np.median(track["strengths"]))
    if strong.sum() < 3:
        raise LayerPlanError("no steady beat found")
    centers, phases = track["centers"][strong], track["phases"][strong]
    # re-unwrap after dropping windows so the curve stays continuous
    period = 60.0 / bpm
    phases = np.unwrap(phases * 2 * np.pi / period) * period / (2 * np.pi)
    phase_at = lambda t: np.interp(t, centers, phases)  # noqa: E731 (flat outside)
    env = envelope
    k0 = math.ceil((0.0 - phase_at(0.0)) / period)
    k1 = math.floor((duration - phase_at(duration)) / period)
    ks = np.arange(k0, k1 + 1)
    beats = ks * period + phase_at(ks * period)
    for _ in range(3):
        beats = ks * period + phase_at(beats)
    beats = snap_to_onsets(beats, env=np.asarray(envelope, dtype=float), frame_seconds=frame_seconds, period=period)
    trend = np.polyfit(centers, phases, 1)
    residual = phases - np.polyval(trend, centers)
    info = {"drift_ms": round(float(np.ptp(residual)) * 1000, 1),
            "mean_bpm": round(60.0 / float(np.median(np.diff(beats))), 4)}
    return BeatMap(beats), info


def snap_to_onsets(beats: np.ndarray, *, env: np.ndarray, frame_seconds: float, period: float,
                   reach: float = 0.06, smooth_beats: int = 9) -> np.ndarray:
    """Move each beat onto its drum hit, smoothed over neighbouring beats.

    The windowed phase sits at the centre of the beat's onset energy, a little
    before the hit, and averages over 12 s. Here each beat finds its strongest
    onset within +/-60 ms; a running median over 9 beats ignores missed or
    extra hits (hi-hats, fills) and keeps the map musical.
    """
    reach_frames = max(1, int(round(min(reach, period / 4) / frame_seconds)))
    threshold = float(np.percentile(env, 75))
    offsets = np.full(len(beats), np.nan)
    for k, t in enumerate(beats):
        i = int(round(t / frame_seconds))
        lo, hi = max(0, i - reach_frames), min(len(env), i + reach_frames + 1)
        if hi - lo < 3:
            continue
        j = lo + int(np.argmax(env[lo:hi]))
        if env[j] >= threshold and lo < j < hi - 1:
            left, mid, right = env[j - 1], env[j], env[j + 1]
            denom = left - 2 * mid + right
            frac = 0.5 * (left - right) / denom if denom < 0 else 0.0
            offsets[k] = (j + frac - t / frame_seconds) * frame_seconds
    if np.count_nonzero(~np.isnan(offsets)) < len(beats) // 3:
        return beats
    half = smooth_beats // 2
    smoothed = np.array([
        np.nanmedian(offsets[max(0, k - half):k + half + 1]) if np.any(~np.isnan(offsets[max(0, k - half):k + half + 1]))
        else np.nan for k in range(len(beats))
    ])
    good = ~np.isnan(smoothed)
    smoothed = np.interp(np.arange(len(beats)), np.flatnonzero(good), smoothed[good])
    snapped = beats + smoothed
    return snapped if np.all(np.diff(snapped) > 0) else beats


def band_flux(y: np.ndarray, *, sr: int, low: float, high: float) -> np.ndarray:
    from scipy.signal import stft

    _, _, spectrum = stft(y, fs=sr, nperseg=512, noverlap=512 - HOP, boundary=None, padded=False)
    freqs = np.fft.rfftfreq(512, 1 / sr)
    band = np.abs(spectrum[(freqs >= low) & (freqs <= high)])
    return np.maximum(0.0, np.diff(band, axis=1, prepend=band[:, :1])).sum(axis=0)


def snare_parity(y: np.ndarray, beats: np.ndarray, *, sr: int = ANALYSIS_SR) -> tuple[int | None, float]:
    """Which beat parity holds the snare: snare-band hits up, kick-band hits down."""
    frame = HOP / sr
    snare = band_flux(y, sr=sr, low=700.0, high=5000.0)
    kick = band_flux(y, sr=sr, low=30.0, high=150.0)

    def at(env: np.ndarray) -> np.ndarray:
        idx = np.clip(np.round(beats / frame).astype(int), 2, len(env) - 3)
        return np.max(np.stack([env[idx + d] for d in range(-2, 3)]), axis=0)

    s, k = at(snare), at(kick)
    even, odd = np.arange(len(beats)) % 2 == 0, np.arange(len(beats)) % 2 == 1
    s_contrast = (s[even].mean() - s[odd].mean()) / (s.mean() + 1e-12)
    k_contrast = (k[even].mean() - k[odd].mean()) / (k.mean() + 1e-12)
    score = s_contrast - k_contrast          # >0: snare on even beats
    confidence = round(float(min(1.0, abs(score) / 2)), 3)
    if confidence < 0.05:
        return None, confidence
    return (0 if score > 0 else 1), confidence


def fold_tempo(bed_bpm: float, vocal_bpm: float) -> float:
    """The bed's real tempo nearest the vocal's (half/double grids)."""
    return min((bed_bpm * f for f in (0.5, 1.0, 2.0)), key=lambda b: abs(math.log(b / vocal_bpm)))


def choose_vocal_anchor(vocal_map: BeatMap, first_word: float, count_shift_beats: int = 0) -> int:
    """The vocal's count-1 candidate: the first kick beat at or after (first
    word - 1 beat), so a short pickup lands just before it. `count_shift_beats`
    must be a whole snare cycle (multiple of 2).
    """
    if count_shift_beats % 2:
        raise LayerPlanError("a count shift must be a whole snare cycle (2 beats): "
                             "1 beat would put the snare on 1 and 3")
    period = vocal_map.period_at(vocal_map.index_at(first_word))
    return vocal_map.kick_index_at_or_after(first_word - period) + count_shift_beats


def choose_bed_entry(bed_map: BeatMap, bed_cue: float, lead_bars: int) -> int:
    """A kick beat `lead_bars` whole bars after the first kick beat past the cue."""
    return bed_map.kick_index_at_or_after(bed_cue) + 4 * lead_bars


# --------------------------------------------------------------------------
# cache


def _fingerprint(path: str) -> str:
    stat = os.stat(path)
    return hashlib.sha256(f"{path}|{stat.st_size}|{stat.st_mtime_ns}".encode()).hexdigest()[:16]


def _cache_get(key: str) -> dict | None:
    try:
        return json.loads(CACHE_PATH.read_text()).get(key)
    except (OSError, ValueError):
        return None


def _cache_put(key: str, value: dict) -> None:
    try:
        data = json.loads(CACHE_PATH.read_text()) if CACHE_PATH.exists() else {}
    except (OSError, ValueError):
        data = {}
    data[key] = value
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(data, indent=1, sort_keys=True))


# --------------------------------------------------------------------------
# measurements of whole files (cached by path, size and mtime)


def measure_drums(path: str, *, prior_bpm: float | None = None) -> dict[str, Any]:
    """Beat map, snare parity, drift and loudness of a drummed recording."""
    import librosa

    key = f"drums|v5|{_fingerprint(path)}|{prior_bpm or 0:.2f}"
    cached = _cache_get(key)
    if cached:
        return cached
    y = load_mono(path)
    duration = len(y) / ANALYSIS_SR
    envelope = librosa.onset.onset_strength(y=y, sr=ANALYSIS_SR, hop_length=HOP)
    bpm = estimate_tempo(y, prior_bpm=prior_bpm)
    beat_map, info = build_beat_map(envelope, frame_seconds=HOP / ANALYSIS_SR, bpm=bpm, duration=duration)
    parity, confidence = snare_parity(y, beat_map.beats)
    beat_map.snare_parity = parity
    result = {**beat_map.to_dict(), "bpm": info["mean_bpm"], "drift_ms": info["drift_ms"],
              "snare_confidence": confidence, "loudness_db": gated_loudness_db(y),
              "duration_seconds": round(duration, 2)}
    _cache_put(key, result)
    return result


def measure_bed(path: str, *, bpm: float | None = None, cue_seconds: float = 0.0) -> dict[str, Any]:
    return measure_drums(path, prior_bpm=bpm)


def measure_vocal(path: str, *, sibling: dict | None, sibling_bpm: float | None) -> dict[str, Any]:
    """Vocal span and loudness; beat map and snare through its full mix."""
    key = f"vocal|v6|{_fingerprint(path)}|{(sibling or {}).get('track_id', '')}|{sibling_bpm or 0:.3f}"
    cached = _cache_get(key)
    if cached:
        return cached
    y = load_mono(path)
    rms_db = rms_db_frames(y)
    duration = len(y) / ANALYSIS_SR
    result: dict[str, Any] = {**vocal_span(rms_db), "rms_db_50ms": rms_db, "loudness_db": gated_loudness_db(y),
                              "duration_seconds": round(duration, 2), "backbeat": "unverified",
                              "real_bpm": None, "beats": None, "snare_parity": None}
    if sibling:
        full = load_mono(sibling["track_id"])
        aligned = align_to_sibling(y, full)
        result["sibling"] = {"track_id": sibling["track_id"], "title": sibling["title"], **aligned}
        if aligned["usable"]:
            drums = measure_drums(sibling["track_id"], prior_bpm=sibling_bpm)
            ratio = float(aligned.get("speed_ratio") or 1.0)
            mapped = BeatMap.from_dict(drums).shifted(aligned["offset_seconds"], duration, ratio)
            result.update(mapped.to_dict(), real_bpm=round(drums["bpm"] * ratio, 4), drift_ms=drums["drift_ms"],
                          snare_confidence=drums["snare_confidence"],
                          backbeat="measured_via_full_mix" if mapped.snare_parity is not None else "unverified")
    _cache_put(key, result)
    return result


def measure_separated_vocal(path: str, *, stem_path: str, prior_bpm: float | None = None, load=None) -> dict[str, Any]:
    """A vocal separated from the full song at `path`: its span and loudness come from the
    stem file's vocal part; its beats and snare are the song's own (a stem is sample-aligned
    with its source, so the offset is exactly 0 and nothing is cross-correlated)."""
    from brain import stem_separation

    key = f"separated-vocal|v2|{_fingerprint(path)}|{_fingerprint(stem_path)}|{prior_bpm or 0:.2f}"
    cached = _cache_get(key)
    if cached:
        return cached
    load = load or stem_separation.load_part_mono
    y = load(stem_path, "vocals", sr=ANALYSIS_SR)
    rms_db = rms_db_frames(y)
    drums = measure_drums(path, prior_bpm=prior_bpm)
    result = {**vocal_span(rms_db), "rms_db_50ms": rms_db, "loudness_db": gated_loudness_db(y),
              "duration_seconds": round(len(y) / ANALYSIS_SR, 2), "beats": drums["beats"],
              "snare_parity": drums["snare_parity"], "real_bpm": drums["bpm"], "drift_ms": drums["drift_ms"],
              "snare_confidence": drums["snare_confidence"],
              "mix_loudness_db": gated_loudness_db(load(stem_path, "mix", sr=ANALYSIS_SR)),
              "backbeat": "measured_via_full_mix" if drums["snare_parity"] is not None else "unverified"}
    _cache_put(key, result)
    return result


def measure_separated_bed(path: str, *, stem_path: str, bpm: float | None = None, load=None) -> dict[str, Any]:
    """The song at `path` with its vocal muted: the song's own beat map, and the loudness
    of drums + bass + other as the deck will play them."""
    from brain import stem_separation

    key = f"separated-bed|v2|{_fingerprint(path)}|{_fingerprint(stem_path)}|{bpm or 0:.2f}"
    cached = _cache_get(key)
    if cached:
        return cached
    drums = measure_drums(path, prior_bpm=bpm)
    load = load or stem_separation.load_part_mono
    result = {**drums, "loudness_db": gated_loudness_db(load(stem_path, "instrumental", sr=ANALYSIS_SR)),
              "mix_loudness_db": gated_loudness_db(load(stem_path, "mix", sr=ANALYSIS_SR))}
    _cache_put(key, result)
    return result


# --------------------------------------------------------------------------
# the plan


def plan_layer(
    vocal_id: str,
    bed_id: str,
    *,
    vocal_bpm: float | None = None,
    bed_bpm: float | None = None,
    bed_cue_seconds: float = 0.0,
    vocal_from_seconds: float = 0.0,
    vocal_to_seconds: float | None = None,
    lead_bars: int = DEFAULT_LEAD_BARS,
    count_shift_beats: int = 0,
    vocal_level_db: float | None = None,
    ending: str = "fade_after_vocal",
    tempo_mode: str = "match_vocal",
    index_path: Path | None = None,
    mixxx_db: Path | None = None,
    measure=None,
    stems=None,
) -> dict[str, Any]:
    """A two-deck layer plan: bed alone for `lead_bars`, then the vocal for its
    whole length over it, then a gentle bed fade or the bed playing out. No rendering.

    Both sides carry beat maps, so hands.stem_layer can ride the instrumental's
    tempo beat by beat under the vocal. `vocal_level_db` sets the vocal against
    the instrumental (None: the calculated balance). `ending` is one of ENDINGS.
    `tempo_mode` says whose tempo the layer runs at: match_vocal (the voice is
    never stretched), match_instrumental, or compromise (a tempo between the two).
    `measure` ((kind, path, **kw) -> dict) is injectable for tests.

    Either id may be a separated part of a full song (brain.stem_separation:
    `separated:vocal:...` or `separated:instrumental:...`). Its stem file then
    plays on the deck with the other parts muted, and its timing is the song's
    own beat map at offset 0. `stems` (separated id -> {role, source_track_id,
    record}) is injectable for tests.
    """
    from brain import stem_separation
    from brain.stem_crate import _mixxx_analysis

    if ending not in ENDINGS:
        raise LayerPlanError(f"unknown ending {ending!r}: choose fade_after_vocal or play_out")
    if not isinstance(tempo_mode, str) or tempo_mode not in TEMPO_MODES:
        raise LayerPlanError(f"unknown tempo mode {tempo_mode!r}: choose match_vocal, match_instrumental or compromise")
    if vocal_level_db is not None:
        if isinstance(vocal_level_db, bool) or not isinstance(vocal_level_db, (int, float)) or not math.isfinite(vocal_level_db):
            raise LayerPlanError("the vocal level must be a number of dB")
        if not VOCAL_LEVEL_DB_RANGE[0] <= vocal_level_db <= VOCAL_LEVEL_DB_RANGE[1]:
            raise LayerPlanError(f"the vocal level must be between {VOCAL_LEVEL_DB_RANGE[0]:.0f} and "
                                 f"+{VOCAL_LEVEL_DB_RANGE[1]:.0f} dB against the instrumental")
    if count_shift_beats % 2:
        raise LayerPlanError("a count shift must be a whole snare cycle (2 beats): "
                             "1 beat would put the snare on 1 and 3")
    resolve = stems or stem_separation.resolve

    def separated(value: str, role: str) -> dict | None:
        if not stem_separation.is_synthetic(value):
            return None
        try:
            found = resolve(value)
        except stem_separation.StaleStems as error:       # missing, damaged, or the song's file changed
            raise LayerPlanError(str(error)) from error
        if found["role"] != role:
            raise LayerPlanError(f"that separated part is the {found['role']} of its song, not the {role}: "
                                 f"choose it from the {'Instrumentals' if found['role'] == 'instrumental' else 'Vocals'} list")
        return found

    vocal_sep, bed_sep = separated(vocal_id, "vocal"), separated(bed_id, "instrumental")
    vocal_stems, bed_stems = (vocal_sep or {}).get("record"), (bed_sep or {}).get("record")
    vocal_source = vocal_sep["source_track_id"] if vocal_sep else vocal_id
    bed_source = bed_sep["source_track_id"] if bed_sep else bed_id
    vocal_row, bed_row = library_row(vocal_source, index_path), library_row(bed_source, index_path)
    vocal_kind = classify_track(vocal_row["title"], vocal_source, vocal_row.get("dj_notes") or "", vocal_row.get("album") or "")
    bed_kind = classify_track(bed_row["title"], bed_source, bed_row.get("dj_notes") or "", bed_row.get("album") or "")
    if not vocal_sep and vocal_kind["kind"] == "full_mix":
        if stem_separation.load_record(vocal_id):
            raise LayerPlanError(f"{vocal_row['title']} is a full song: choose its separated vocal from the Vocals "
                                 "list (it is marked separated)")
        raise LayerPlanError(f"{vocal_row['title']} is a full song and its vocal has not been separated yet: use "
                             f"{stem_separation.MAKE_STEMS} on the Stems page for it first, then choose its separated vocal")
    if not vocal_sep and vocal_kind["kind"] != "vocals_only":
        raise LayerPlanError(f"{vocal_row['title']} is not marked vocals-only (it is {vocal_kind['kind']}); "
                             "mark it by hand if the name hides it")
    if bed_kind["kind"] == "vocals_only":
        raise LayerPlanError("the bed must have a beat: choose an instrumental (or a full mix)")
    siblings = [] if vocal_stems else find_siblings(vocal_row, index_path)
    played = [stem["stem_file"] for stem in (vocal_stems, bed_stems) if stem]
    analysis = _mixxx_analysis([vocal_source, bed_source, *played, *[s["track_id"] for s in siblings]], mixxx_db)
    sibling = next((s for s in siblings if (analysis.get(s["track_id"]) or {}).get("bpm")), None) or (
        siblings[0] if siblings else None)
    sibling_prior = ((analysis.get(sibling["track_id"]) or {}).get("bpm") or sibling.get("bpm")) if sibling else None
    measure = measure or _measure
    if vocal_stems:
        vocal = dict(measure("separated_vocal", vocal_source, stem_path=vocal_stems["stem_file"],
                             prior_bpm=(analysis.get(vocal_source) or {}).get("bpm") or vocal_row.get("bpm")))
    else:
        vocal = dict(measure("vocal", vocal_id, sibling=sibling, sibling_bpm=sibling_prior))
    vocal.update(vocal_span(vocal["rms_db_50ms"], start_seconds=vocal_from_seconds, end_seconds=vocal_to_seconds))
    bed_prior = bed_bpm or (analysis.get(bed_source) or {}).get("bpm") or bed_row.get("bpm")
    if vocal.get("real_bpm") and bed_prior:
        bed_prior = fold_tempo(float(bed_prior), float(vocal["real_bpm"]))
    if bed_stems:
        bed = measure("separated_bed", bed_source, stem_path=bed_stems["stem_file"], bpm=bed_prior)
    else:
        bed = measure("bed", bed_id, bpm=bed_prior, cue_seconds=bed_cue_seconds)
    bed_map = BeatMap.from_dict(bed)
    if bed_map.snare_parity is None:
        raise LayerPlanError("could not tell the instrumental's snare from its kick; choose a bed with a clear backbeat")
    if vocal.get("beats"):
        vocal_map = BeatMap.from_dict(vocal)
        backbeat = "measured" if vocal_map.snare_parity is not None else "unverified"
    else:
        tempo = vocal_bpm or (analysis.get(vocal_source) or {}).get("bpm") or vocal_row.get("bpm")
        if not tempo:
            raise LayerPlanError("the vocal's tempo is unknown: no full mix of the same song lines up with it "
                                 "and the acapella has no BPM; these tracks need analyzing first")
        tempo = fold_tempo(float(tempo), float(bed["bpm"]))
        period = 60.0 / tempo
        start = vocal["first_seconds"] % period
        vocal_map = BeatMap(np.arange(start, float(vocal["duration_seconds"]), period), None)
        backbeat = "unverified"
    if vocal_map.snare_parity is None and backbeat == "unverified":
        anchor_index = max(0, round(vocal_map.index_at(vocal["first_seconds"]))) + count_shift_beats
    else:
        anchor_index = choose_vocal_anchor(vocal_map, vocal["first_seconds"], count_shift_beats)
    entry_index = choose_bed_entry(bed_map, bed_cue_seconds, lead_bars)
    vocal_period = vocal_map.period_at(anchor_index)
    bed_period = bed_map.period_at(entry_index)
    ratio = bed_period / vocal_period            # the vocal's tempo over the instrumental's
    vocal_bpm_here, bed_bpm_here = 60.0 / vocal_period, 60.0 / bed_period
    # Deck speeds (source seconds per real second). Matching the vocal leaves the voice alone.
    # compromise: the plain average of the two tempos, (vocal BPM + instrumental BPM) / 2
    vocal_rate = {"match_vocal": 1.0, "match_instrumental": 1.0 / ratio,
                  "compromise": (1.0 + 1.0 / ratio) / 2}[tempo_mode]
    rate = ratio * vocal_rate
    layer_bpm = vocal_bpm_here * vocal_rate
    anchor = vocal_map.time_at(anchor_index)
    cue = max(0.0, vocal_from_seconds, vocal_map.time_at(anchor_index - PREROLL_BEATS))
    if cue > vocal["first_seconds"]:
        cue = max(0.0, vocal["first_seconds"] - 0.05)
    end_index = vocal_map.index_at(vocal["last_seconds"]) + 4          # one bar after the last word
    bed_last_needed = entry_index + (end_index - anchor_index) + 16
    bed_duration = float(bed.get("duration_seconds") or bed_row.get("duration_seconds") or 0)
    warnings = []
    for name, moved in (("vocal", vocal_rate), ("instrumental", rate)):
        percent = round((moved - 1) * 100, 2)             # the same figure the plan reports
        if abs(percent) > WARN_MOVEMENT_PERCENT:           # exactly 8% does not warn
            warnings.append(f"the {name} is moved {percent:+.1f}% to reach {layer_bpm:.1f} BPM: more than "
                            f"{WARN_MOVEMENT_PERCENT:.0f}%, so it will sound stretched even with the pitch held; "
                            "another tempo choice or a closer instrumental moves it less")
    if bed_last_needed > len(bed_map.beats) - 1:
        warnings.append(f"the instrumental runs out {bed_last_needed - len(bed_map.beats) + 1:.0f} beats before "
                        "the vocal does; the layer fades with the instrumental's last 16 beats")
    if float(bed.get("drift_ms") or 0) > 60:
        warnings.append(f"the instrumental's tempo drifts about {bed['drift_ms']:.0f} ms over the song (live or "
                        "tape-era drums); its deck rides the pitch to keep the snares on the vocal's")
    if backbeat == "unverified":
        warnings.append("no full mix of this song lines up with the acapella: the vocal's snare is not measured, "
                        "so the backbeat is unverified (the instrumental's is); listen for the count")
    if vocal_stems or bed_stems:
        levels = _separated_levels(
            vocal, bed, "instrumental_only" if bed_stems else bed_kind["kind"],
            vocal_gain=_played_gain(vocal_stems, analysis, vocal_source),
            bed_gain=_played_gain(bed_stems, analysis, bed_source),
            vocal_separated=bool(vocal_stems), bed_separated=bool(bed_stems), vocal_level_db=vocal_level_db)
    else:
        levels = _levels(vocal, bed, bed_kind["kind"], analysis.get(vocal_id), analysis.get(bed_id),
                         vocal_level_db=vocal_level_db)
    return {
        "version": 2,
        "kind": "vocal_over_instrumental",
        "vocal": {
            "track_id": vocal_id, "label": f"{vocal_row['artist']} — {vocal_row['title']}",
            "bpm": round(vocal_bpm_here, 4),
            "tempo_source": "its_own_song" if vocal_stems else ("full_mix" if vocal.get("beats") else "mixxx_or_tags"),
            **_stem_side(vocal_sep, vocal),
            "from_seconds": vocal_from_seconds, "to_seconds": vocal_to_seconds,
            "cue_seconds": round(cue, 4), "anchor_index": int(anchor_index), "anchor_seconds": round(anchor, 4),
            "first_word_seconds": vocal["first_seconds"], "last_word_seconds": vocal["last_seconds"],
            "end_index": round(end_index, 3), "beat_map": vocal_map.to_dict(), "sibling": vocal.get("sibling"),
            "drift_ms": vocal.get("drift_ms"),
        },
        "bed": {
            "track_id": bed_id, "label": f"{bed_row['artist']} — {bed_row['title']}", "kind": bed_kind["kind"],
            "bpm": round(bed_bpm_here, 4), "mean_bpm": bed.get("bpm"),
            "mixxx_bpm": (analysis.get(bed_source) or {}).get("bpm"),
            "cue_seconds": bed_cue_seconds, "entry_index": int(entry_index),
            "entry_seconds": round(bed_map.time_at(entry_index), 4),
            "snare_confidence": bed.get("snare_confidence"), "drift_ms": bed.get("drift_ms"),
            "duration_seconds": bed_duration or None, "beat_map": bed_map.to_dict(),
            **_stem_side(bed_sep, bed),
        },
        "tempo": {"bed_rate": round(rate, 5), "vocal_rate": round(vocal_rate, 5), "mode": tempo_mode,
                  "layer_bpm": round(layer_bpm, 3),
                  "note": ("the vocal plays at its own speed" if vocal_rate == 1.0 else
                           f"the vocal plays at x{vocal_rate:.4f} with the pitch held")
                          + "; the instrumental's deck follows it beat by beat (keylock on)"},
        "alignment": {"backbeat": backbeat, "count1": "guessed", "count_shift_beats": count_shift_beats,
                      "alternatives": [count_shift_beats - 2, count_shift_beats + 2],
                      "tolerance_ms": TOLERANCE_MS, "lead_bars": lead_bars},
        "tempo_mode": tempo_mode,
        "playback_bpm": round(layer_bpm, 3),
        "vocal_source_bpm": round(vocal_bpm_here, 4), "vocal_playback_bpm": round(layer_bpm, 3),
        "vocal_tempo_movement_percent": round((vocal_rate - 1) * 100, 2),
        "bed_source_bpm": round(bed_bpm_here, 4), "bed_playback_bpm": round(layer_bpm, 3),
        "bed_tempo_movement_percent": round((rate - 1) * 100, 2),
        "levels": levels,
        "resolved_vocal_level_db": levels["vocal_level_db"],
        "vocal_level_source": levels["vocal_level_source"],
        "ending": ending,
        "first_word": vocal["first_seconds"],
        "last_word": vocal["last_seconds"],
        "layer_seconds": round(vocal["last_seconds"] - anchor, 2),
        "fade_beats": 16,
        "warnings": warnings,
    }


def _levels(vocal: dict, bed: dict, bed_kind: str, vocal_mixxx: dict | None, bed_mixxx: dict | None,
            *, vocal_level_db: float | None = None) -> dict:
    """Deck gains. `vocal_level_db` (the vocal against the instrumental) replaces only the
    calculated balance; the louder side is always the one turned down, never boosted."""
    replaygain = bool((vocal_mixxx or {}).get("replaygain") and (bed_mixxx or {}).get("replaygain"))
    # How much louder the vocal's file is than the instrumental's once Mixxx has played them:
    # nothing when ReplayGain has levelled both, else our own gated loudness.
    source_db = 0.0 if replaygain else float(vocal["loudness_db"]) - float(bed["loudness_db"])
    bed_pregain = BED_PREGAIN
    vocal_pregain = 1.0
    if vocal_level_db is not None:
        wanted = 10 ** ((float(vocal_level_db) - source_db) / 20)      # vocal gain over instrumental gain
        vocal_pregain = BED_PREGAIN * wanted
        if vocal_pregain > 1.0:                                        # never boost: lower the instrumental
            vocal_pregain, bed_pregain = 1.0, 1.0 / wanted
        vocal_pregain, bed_pregain = round(vocal_pregain, 3), round(bed_pregain, 3)
        if min(vocal_pregain, bed_pregain) < 0.05:
            raise LayerPlanError(f"a vocal level of {vocal_level_db:+.1f} dB would all but silence one of these "
                                 "two tracks; choose a level closer to 0")
    elif not replaygain:
        # No ReplayGain on both: equalize from our own gated loudness, by
        # turning the louder one down (never boosting into clipping).
        if source_db > 0:
            vocal_pregain = round(10 ** (-source_db / 20), 3)
        else:
            bed_pregain = round(BED_PREGAIN * 10 ** (source_db / 20), 3)
        vocal_pregain = max(0.25, vocal_pregain)
        bed_pregain = max(0.25, bed_pregain)
    full = bed_kind == "full_mix"
    return {
        "method": "mixxx_replaygain" if replaygain else "measured_gated_loudness",
        "vocal_pregain": vocal_pregain, "bed_pregain": bed_pregain,
        "vocal_level_db": round(source_db + 20 * math.log10(vocal_pregain / bed_pregain), 2),
        "vocal_level_source": "calculated" if vocal_level_db is None else "explicit",
        "bed_eq": {"low": 1.0, "mid": BED_MID_FULL_MIX if full else BED_MID_INSTRUMENTAL,
                   "high": BED_HIGH_FULL_MIX if full else 1.0},
        "note": "bed a little under the vocal; a full-mix bed also dips its mids and highs so its own singer steps back",
    }


def _stem_side(found: dict | None, measured: dict) -> dict:
    """What a deck needs to play one side from a stem file, and what lets the performer check
    just before playing that the file still belongs to the song. An ordinary track is `studio`."""
    if not found:
        return {"material_type": "studio", "separated": False}
    from brain import stem_separation

    record, role = found["record"], found["role"]
    mask = stem_separation.stem_mask(role)
    return {
        "material_type": "separated", "separated": True, "separated_role": role,
        "source_track_id": found["source_track_id"], "stem_file": record["stem_file"],
        "source_fingerprint": record["source_fingerprint"], "cache_key": record["key"],
        "separation_model": record.get("model"), "source_offset_seconds": 0.0,
        "stem_mask": mask,                                    # lane order: drums, bass, other, vocals
        "retained_stems": [name for name, sounds in mask.items() if sounds],
        "muted_stems": [name for name, sounds in mask.items() if not sounds],
        "part_loudness_db": measured.get("loudness_db"), "mix_loudness_db": measured.get("mix_loudness_db"),
        "timing_source": "source_song",
    }


def _played_gain(record: dict | None, analysis: dict, track_id: str) -> float | None:
    """ReplayGain (dB) Mixxx applies to the file this side plays, or None when it has none.
    A stem file carries its own tag from the day it is made; Mixxx's library wins once it has one."""
    known = (analysis.get(record["stem_file"] if record else track_id) or {}).get("replaygain")
    if known:
        return 20 * math.log10(float(known))
    if record and record.get("replaygain_db") is not None:
        return float(record["replaygain_db"])
    return None


def _separated_levels(vocal: dict, bed: dict, bed_kind: str, *, vocal_gain: float | None, bed_gain: float | None,
                      vocal_separated: bool, bed_separated: bool, vocal_level_db: float | None = None) -> dict:
    """Deck gains when a side plays from separated stems.

    A separated part is quieter than its whole song, and Mixxx levels the whole
    song, not the part. So the level each side really plays at is worked out:
    with ReplayGain on both files the part sits (part - song) dB under the
    common loudness; otherwise it is the measured loudness plus whatever gain
    Mixxx applies. With no level set the vocal sits where a studio acapella
    would, a little over the instrumental. Never boosts: the louder side is
    turned down.
    """
    def under_song(side: dict, is_separated: bool) -> float:
        return float(side["loudness_db"]) - float(side["mix_loudness_db"]) if is_separated else 0.0

    if vocal_gain is not None and bed_gain is not None:
        source_db = under_song(vocal, vocal_separated) - under_song(bed, bed_separated)
        method = "mixxx_replaygain_and_separated_parts"
    else:
        source_db = (float(vocal["loudness_db"]) + (vocal_gain or 0.0)) - (float(bed["loudness_db"]) + (bed_gain or 0.0))
        method = "measured_loudness_of_separated_parts"
    target = vocal_level_db if vocal_level_db is not None else -20 * math.log10(BED_PREGAIN)
    wanted = 10 ** ((float(target) - source_db) / 20)                 # vocal gain over instrumental gain
    vocal_pregain, bed_pregain = BED_PREGAIN * wanted, BED_PREGAIN
    if vocal_pregain > 1.0:                                            # never boost: lower the instrumental
        vocal_pregain, bed_pregain = 1.0, 1.0 / wanted
    vocal_pregain, bed_pregain = round(vocal_pregain, 3), round(bed_pregain, 3)
    if min(vocal_pregain, bed_pregain) < 0.05:
        raise LayerPlanError(f"a vocal level of {float(target):+.1f} dB would all but silence one of these "
                             "two tracks; choose a level closer to 0")
    full = bed_kind == "full_mix"
    return {
        "method": method, "vocal_pregain": vocal_pregain, "bed_pregain": bed_pregain,
        "vocal_level_db": round(source_db + 20 * math.log10(vocal_pregain / bed_pregain), 2),
        "vocal_level_source": "calculated" if vocal_level_db is None else "explicit",
        "bed_eq": {"low": 1.0, "mid": BED_MID_FULL_MIX if full else BED_MID_INSTRUMENTAL,
                   "high": BED_HIGH_FULL_MIX if full else 1.0},
        "note": "levels follow the measured loudness of the separated parts; the louder side is turned down",
    }


def _measure(kind: str, path: str, **kwargs) -> dict:
    if kind == "vocal":
        return measure_vocal(path, **kwargs)
    if kind == "separated_vocal":
        return measure_separated_vocal(path, **kwargs)
    if kind == "separated_bed":
        return measure_separated_bed(path, **kwargs)
    return measure_bed(path, **kwargs)


def resolved_level(plan: dict) -> tuple[float, str]:
    """(vocal level against the instrumental in dB, 'explicit' or 'calculated'); older plans
    carry only the two gains, which are used as they stand."""
    levels = plan["levels"]
    if plan.get("resolved_vocal_level_db") is not None:
        return float(plan["resolved_vocal_level_db"]), str(plan.get("vocal_level_source") or "calculated")
    return round(20 * math.log10(float(levels["vocal_pregain"]) / float(levels["bed_pregain"])), 2), "calculated"


def describe(plan: dict) -> list[str]:
    v, b, a, t, lv = plan["vocal"], plan["bed"], plan["alignment"], plan["tempo"], plan["levels"]
    ending = plan.get("ending", "fade_after_vocal")
    vocal_rate = float(t.get("vocal_rate", 1.0))
    layer_bpm = float(t.get("layer_bpm") or v["bpm"])
    level_db, level_source = resolved_level(plan)
    after = (f"then a {plan['fade_beats']}-beat fade of the instrumental" if ending == "fade_after_vocal" else
             "then the instrumental plays on to the end of its recording at the same level and tempo, with no fade")
    match = {"match_vocal": "matching the vocal's tempo", "match_instrumental": "matching the instrumental's tempo",
             "compromise": "a compromise between the two tempos"}[plan.get("tempo_mode", "match_vocal")]
    v_from = "; separated from the full song, its other parts muted" if v.get("separated") else ""
    b_from = "; separated from the full song, its vocal muted" if b.get("separated") else ""
    lines = [
        f"vocal:        {v['label']}  ({v['bpm']} BPM, timing from {v['tempo_source']}{v_from})",
        f"instrumental: {b['label']}  ({b['bpm']} BPM here; deck starts at x{t['bed_rate']} and follows the vocal{b_from})",
        f"tempo:        {layer_bpm:.1f} BPM, {match}: the vocal plays {_moved(vocal_rate)}, "
        f"the instrumental {_moved(float(t['bed_rate']))} (pitch held on both)",
        f"backbeat:     {a['backbeat']}; count 1 {a['count1']} (A/B: count shift {a['alternatives'][0]} or {a['alternatives'][1]})",
        f"instrumental alone for {a['lead_bars']} bars, then the vocal's {v['anchor_seconds']:.2f}s lands on the "
        f"instrumental's {b['entry_seconds']:.2f}s (both kick beats); the vocal deck starts at {v['cue_seconds']:.2f}s",
        f"layer {plan['layer_seconds'] / vocal_rate:.0f}s (to the last word at {v['last_word_seconds']:.1f}s), {after}",
        f"ending:       {'fade after the vocal' if ending == 'fade_after_vocal' else 'instrumental plays out'}",
        f"vocal level:  {level_db:+.1f} dB against the instrumental "
        f"({'the level you set' if level_source == 'explicit' else 'calculated; none was set'})",
        f"levels ({lv['method']}): vocal gain {lv['vocal_pregain']}, instrumental gain {lv['bed_pregain']}, "
        f"instrumental EQ mid {lv['bed_eq']['mid']} high {lv['bed_eq']['high']}",
    ]
    if v.get("sibling"):
        s = v["sibling"]
        speed = float(s.get("speed_ratio") or 1.0)
        at = "" if abs(speed - 1.0) < 1e-6 else f", the vocal's file runs {(speed - 1) * 100:+.2f}% against it"
        lines.append(f"timing source: {s['title']} (offset {s['offset_seconds']:+.3f}s, confidence {s['confidence']}, "
                     f"halves agree within {s['half_disagreement_ms']} ms{at}, {'used' if s['usable'] else 'NOT used'})")
    lines += [f"warning: {w}" for w in plan["warnings"]]
    return lines


def _moved(rate: float) -> str:
    return "at its own speed" if abs(rate - 1) < 0.0005 else f"{(rate - 1) * 100:+.1f}%"
