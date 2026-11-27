"""Repeatable song lookup for the experimental Phil Harris combos.

From repository root:
  .venv/bin/python docs/live_experiments/phil_harris_combos.py --song hiphop --combo baseline --dry-run
  .venv/bin/python docs/live_experiments/phil_harris_combos.py --song rnb --combo slip_filter --dry-run

This is not a saved mix and does not promote any verdict. Song choices are
candidates, not listening-approved excerpts. Defaults preserve source 0:00.
Remaining flags go to hands.fx_combos (including --live and confirmations).
"""
import argparse
import math
from pathlib import Path
import sys
import sqlite3
from contextlib import closing

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hands.live_kit import library_track
from brain.library_index import current_index_path
from hands.fx_combos import main as combo_main

SONGS = {
    'hiphop': ('50 Cent', 'In Da Club', '01-Studio Albums/2003'),
    'rnb': ('Joe', 'All That I Am', '01. Albums/(1997)'),
}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--song',choices=SONGS,required=True)
    p.add_argument('--cue-seconds',type=float,default=0)
    p.add_argument('--source-end-seconds',type=float,default=60)
    p.add_argument('--phase-offset-seconds',type=float)
    args,rest=p.parse_known_args(argv)
    artist,title,hint=SONGS[args.song]
    source=library_track(artist,title,hint)
    index=Path(current_index_path()).resolve()
    with closing(sqlite3.connect(index.as_uri()+'?mode=ro',uri=True)) as db:
        row=db.execute('SELECT bpm,first_beat_seconds FROM beat_phase WHERE track_id=?',(source,)).fetchone()
    if row is None or not all(v is not None and math.isfinite(v) for v in row) or row[0]<=0:
        raise SystemExit('Need a verified native grid for this exact recording; no guessed BPM')
    bpm,first=row
    phase=args.phase_offset_seconds
    if phase is None:
        phase=(first-args.cue_seconds)%(60/bpm)
    print(f'Candidate: {artist} — {title}; native grid {bpm:.6f} BPM; effect offset {phase:.6f}s. '
          'Stored grid is not listening approval.',file=sys.stderr)
    # Keep a visible module marker for shared process detection without a second
    # child lifecycle. The shared guard also recognizes this example's filename.
    combo_main(['--source',source,'--cue-seconds',str(args.cue_seconds),
                '--source-end-seconds',str(args.source_end_seconds),'--bpm',str(bpm),
                '--phase-offset-seconds',str(phase),*rest])


if __name__=='__main__':
    main()
