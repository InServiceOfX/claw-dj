# /// script
# requires-python = ">=3.13"
# dependencies = ["demucs==4.1.0", "numpy", "soundfile"]
# ///
"""Separate one song into a Mixxx stem file (drums, bass, other, vocals).

This file runs in its own uv environment (`uv run --script`), so PyTorch and
Demucs never enter claw-dj's base install. It imports nothing from the repo.
brain.stem_separation starts it as a child process and owns the cache.

    uv run --script brain/stem_separate_worker.py SOURCE TARGET.stem.mp4
        [--title T] [--artist A] [--model htdemucs]

It prints one JSON object per line: {"phase": ...} while it works and a final
{"done": true, ...}. The target is written beside itself as a `.partial` file
and renamed only when complete, so a stopped run leaves no half file behind.

Measured on Ernest's Mac (2026-11-29): the CPU separates a 5-minute song in
about 60 s and the stems add back up to the song within about -42 dB. The
Apple GPU (MPS) is faster but returns wrong audio, so it is never used here.
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RATE = 44100
STEM_ORDER = ("drums", "bass", "other", "vocals")      # the order Mixxx's stem controls use
MAX_RESIDUAL_DB = -20.0                                # parts minus song, against the song (the good CPU path measures about -29)
MANIFEST = {
    "version": 1,
    "mastering_dsp": {
        "compressor": {"enabled": False, "ratio": 3, "output_gain": 0.5, "release": 0.3, "attack": 0.003,
                       "input_gain": 0.5, "threshold": 0, "hp_cutoff": 300, "dry_wet": 50},
        "limiter": {"enabled": False, "release": 0.05, "threshold": 0, "ceiling": -0.35},
    },
    "stems": [
        {"name": "Drums", "color": "#009E73"},
        {"name": "Bass", "color": "#D55E00"},
        {"name": "Other", "color": "#CC79A7"},
        {"name": "Vocals", "color": "#56B4E9"},
    ],
}


def say(**fields) -> None:
    print(json.dumps(fields), flush=True)


# --------------------------------------------------------------------------
# the stem manifest: Mixxx treats an MP4 as stems only when moov/udta/stem exists


def _boxes(data: bytes, start: int, end: int):
    at = start
    while at + 8 <= end:
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        header = 8
        if size == 1:
            size = struct.unpack(">Q", data[at + 8:at + 16])[0]
            header = 16
        elif size == 0:
            size = end - at
        if size < header:
            raise ValueError("damaged MP4 box")
        yield kind, at, header, size
        at += size


def with_stem_manifest(data: bytes, manifest: dict = MANIFEST) -> bytes:
    """The same MP4 with the manifest added under moov/udta (unchanged if present).

    Only a file whose moov box comes last is handled (ffmpeg's default layout):
    nothing after moov moves, so no chunk offset needs rewriting.
    """
    top = list(_boxes(data, 0, len(data)))
    if not top or top[-1][0] != b"moov" or top[-1][2] != 8:
        raise ValueError("the moov box is not last; the stem manifest cannot be added safely")
    _, moov_at, _, moov_size = top[-1]
    moov_end = moov_at + moov_size
    payload = json.dumps(manifest, separators=(",", ":")).encode()
    stem = struct.pack(">I4s", 8 + len(payload), b"stem") + payload
    udta = [box for box in _boxes(data, moov_at + 8, moov_end) if box[0] == b"udta"]
    if udta:
        _, udta_at, udta_header, udta_size = udta[0]
        if udta_header != 8:
            raise ValueError("unexpected extended udta box")
        if any(box[0] == b"stem" for box in _boxes(data, udta_at + 8, udta_at + udta_size)):
            return data
        insert_at = udta_at + udta_size
        added = stem
        body = data[:udta_at] + struct.pack(">I", udta_size + len(stem)) + data[udta_at + 4:insert_at] + stem + data[insert_at:]
    else:
        added = struct.pack(">I4s", 8 + len(stem), b"udta") + stem
        body = data[:moov_end] + added + data[moov_end:]
    return body[:moov_at] + struct.pack(">I", moov_size + len(added)) + body[moov_at + 4:]


# --------------------------------------------------------------------------


def decode(path: str):
    import numpy as np

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).T.copy()


def separate(audio, model_name: str):
    """(stems in STEM_ORDER as numpy [4, 2, n], residual dB of mix minus their sum)."""
    import numpy as np
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model

    torch.set_num_threads(4)     # measured: 4 threads took 60 s for a 5-minute song, 8 took 72 s
    model = get_model(model_name)
    model.eval()
    wav = torch.from_numpy(audio)
    ref = wav.mean(0)
    mean, std = ref.mean(), ref.std() + 1e-8
    with torch.no_grad():
        out = apply_model(model, ((wav - mean) / std)[None], device="cpu", shifts=1, split=True,
                          overlap=0.25, progress=False)[0]
    out = (out * std + mean).numpy()
    names = list(model.sources)
    stems = np.stack([out[names.index(name)] for name in STEM_ORDER])
    residual = audio - stems.sum(0)
    residual_db = float(20 * np.log10(np.sqrt(np.mean(residual ** 2)) + 1e-12))
    mix_db = float(20 * np.log10(np.sqrt(np.mean(audio ** 2)) + 1e-12))
    return stems, residual_db - mix_db


def write_stem_file(audio, stems, target: Path, *, title: str, artist: str) -> None:
    import soundfile as sf

    partial = target.with_name(target.name + ".partial")
    with tempfile.TemporaryDirectory(prefix="clawdj-stems-") as folder:
        files = [Path(folder) / "mix.wav"]
        sf.write(files[0], audio.T, RATE, subtype="FLOAT")
        for name, stem in zip(STEM_ORDER, stems):
            files.append(Path(folder) / f"{name}.wav")
            sf.write(files[-1], stem.T, RATE, subtype="FLOAT")
        command = ["ffmpeg", "-v", "error", "-y"]
        for path in files:
            command += ["-i", str(path)]
        for index in range(len(files)):
            command += ["-map", f"{index}:a"]
        # Lossless, so the stem file stays sample-aligned with its source (no encoder delay).
        command += ["-c:a", "alac", "-sample_fmt", "s16p", "-disposition:a:0", "default"]
        for index in range(1, len(files)):
            command += [f"-disposition:a:{index}", "0"]
        if title:
            command += ["-metadata", f"title={title}"]
        if artist:
            command += ["-metadata", f"artist={artist}"]
        command += ["-metadata", "comment=claw-dj separated stems (Demucs): drums, bass, other, vocals",
                    "-f", "mp4", str(partial)]
        subprocess.run(command, check=True)
    partial.write_bytes(with_stem_manifest(partial.read_bytes()))
    os.replace(partial, target)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("source")
    parser.add_argument("target")
    parser.add_argument("--title", default="")
    parser.add_argument("--artist", default="")
    parser.add_argument("--model", default="htdemucs")
    args = parser.parse_args(argv)
    target = Path(args.target)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.nice(10)              # a live mix in Mixxx comes first; this work can wait its turn
    except OSError:
        pass
    started = time.time()
    try:
        say(phase="decoding")
        audio = decode(args.source)
        seconds = audio.shape[1] / RATE
        if seconds < 5:
            raise ValueError("the song is too short to separate")
        say(phase="separating", song_seconds=round(seconds, 1), expected_seconds=round(seconds / 5))
        stems, residual_db = separate(audio, args.model)
        if residual_db > MAX_RESIDUAL_DB:
            raise ValueError(f"the separated parts do not add back up to the song ({residual_db:.0f} dB apart); "
                             "nothing was written")
        say(phase="writing")
        write_stem_file(audio, stems, target, title=args.title, artist=args.artist)
    except (subprocess.CalledProcessError, OSError, ValueError, RuntimeError) as error:
        detail = getattr(error, "stderr", b"") or b""
        say(done=False, error=(detail.decode(errors="replace").strip() or str(error))[:400])
        return 1
    say(done=True, target=str(target), song_seconds=round(seconds, 2), residual_db=round(residual_db, 1),
        took_seconds=round(time.time() - started, 1), model=args.model, sample_rate=RATE,
        size_bytes=target.stat().st_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
