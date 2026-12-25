# Six TikTok clips, and one move from them: the old voice over the new beat

Received: 2026-12-24, about 23:42. Action: research (file, transcribe, judge)
and add (a voice carry-over as an audition). Affected accepted intent: combo 1
with Ernest's setting (`2026-12-24-combo1-echo-while-held.md`) and the
separated parts of a song (`docs/intents/request__stem_layers_inside_a_mix_plan.md`).
Status: coded, tested silently on the decks, waiting for Ernest's ears. **Nobody
has heard it.**

## Original intent (exact, tracking parameters left out of the links)

> Also take a look at these tik tok videos:
> https://www.tiktok.com/@djphilharris/video/7722150795843587350
> https://www.tiktok.com/@4thplace.tyo/video/7710204514669825287
> https://www.tiktok.com/@ry4nchong/video/7704483031951691021
> https://www.tiktok.com/@jameshype/video/7701055119768440097
> https://www.tiktok.com/@offtherackjack/video/7705847682903919904
> https://www.tiktok.com/@djkevinsong/video/7722950326306999554 i downloaded them
> here as well in the respective order as well: [six files in Downloads] please
> rename the files appropriately for a descriptive short slug and then move into
> somewhere else that's appropriate, parse these videos take key screenshots,
> take audio transcripts and then judge if any of this is worth incorporating or
> building the skill or Python or Rust functions, even going so far as to
> committing changes to mixxx in order to unlock new features, unlock new
> capabilities to DJ'ing

## Judgement

| Clip | What it shows | Verdict |
|---|---|---|
| @offtherackjack | The old song's voice rides the new song's beat for five bars | **Built** (below) |
| @ry4nchong | The same move step by step: same key, close tempo, the new song has no voice there | Its pair rules are the ones used here |
| @4thplace.tyo | The bass leaves, a famous intro stands clear, its drums land | Try second, with an overlap: Ernest disliked a gap |
| @djkevinsong | Basics first: long intros, EQ swap, song choice | Nothing new; a reminder that the mid and high EQ moves are still labels only |
| @djphilharris | One stab played as a melody on the sampler | Not now; the creator says nobody does it live |
| @jameshype | Fader against jog-wheel chops | Not now; it cuts the music up on purpose |

Details, frames and transcripts: `docs/research/tiktok-dj-transitions/`.
**No change to Mixxx is needed.** The fork already plays a separated copy
(`.stem.mp4`) and gives each part its own fader.

## What was built

A preview flag for one blend. Nothing in a saved plan changes, and a full mix
does not use it until Ernest likes it by ear.

1. The old song plays from its separated copy, which sounds like the original
   while all four parts are up.
2. The new song comes in under it and rises over 16 counts.
3. The old song's drums, bass and music leave over 8 counts. Its voice stays.
4. The voice rides the new beat alone, then leaves through combo 1's Echo and
   16-count fade.

| Setting | What it changes | Range |
|---|---|---|
| `--voice-lead-beats N` | how long the voice stays after its band is gone, counted back from the moment the old song is out | 8 to 32 |
| `--band-fade-beats N` | how gently the drums, bass and music leave | 4 to 16, default 8 |
| `--start-beat N` | on which beat of the old song the new one comes in; whole bars only, so the backbeat keeps its match | any beat in the same place of the bar |
| `--combo1` | plays an ordinary blend as combo 1 with Ernest's setting, without the voice part | on or off |

`--fx-wet`, `--fx-feedback`, `--fx-lead-beats` and the other combo 1 flags still
work beside them. With Ernest's setting the Echo comes on 24 beats before the voice
is gone; `--fx-lead-beats 16` keeps the words dry until the voice starts to fade.

```sh
.venv/bin/python -m hands.audition_transition --plan hip-hop-anthology-vol-01 \
  --transition 143 --voice-lead-beats 32 --start-beat 275
```

AZ feat. SWV, Hey AZ → A Tribe Called Quest, The Pressure: both in D, 0.8% apart
in tempo, and SWV sing the hook alone over the new beat for eight bars. A second
pair to try: 167, I'll Be There For You (Razor Sharp Mix) → One Love (Remix), with
`--voice-lead-beats 16 --start-beat 276`.

## Rules

- VC1. The band never leaves before the new song is playing: that would be the
  gap Ernest disliked. The new song is in at least the voice's lead plus the
  band's fade before the old one is gone.
- VC2. The outgoing deck holds the separated copy, with four parts sounding at
  full, or the hand-over refuses before anything plays. A song without a copy gets
  one first (about a minute, once per song); `--dry-run` only says so.
- VC3. Mixxx reads the copy's beat grid by itself. The hand-over is timed on that
  grid when it is the same beat (within 60 ms) at the same tempo, and refused
  otherwise.
- VC4. All parts are back at full when the hand-over is over, also after a failure.
- VC5. A blend that does something combo 1 cannot do is refused with the reason: a
  nudge in milliseconds, a measured start, a key or tempo hold, a loop, a voice
  layer, or an old song that jumps just before it.
- VC6. A preview is a preview: no plan file is written and no listening approval is
  recorded.

## Checked on the decks, silently

The first pair from start to finish, read from a second connection while it ran:

- the separated copy (112 MB) was made on the way; its beat grid sits 9 ms from the
  original's, and the hand-over was timed on it;
- counted from the beat the new song came in: up by 16, the old drums, bass and
  music leaving from 8 and gone at 16.0, the voice at full until 32 and out at 48,
  the Echo on from 24;
- the two decks 0.0 ms apart, never a moment with both of them low;
- all four parts, faders and effects back where they were.

The second pair ran the same way: the band gone 16.0 beats after the new song came
in, the decks 0.0 ms apart, everything back afterwards. Both songs have their
separated copy on this Mac now, so the first audition starts right away.

How it sounds is not known. In particular nobody has checked by ear whether the
voice and the new song's own melody suit each other.

## Choosing a pair

By key first, then tempo, then the backbeat (`brain.backbeat_check`). The old song
needs a passage worth hearing without its band, and the new one a stretch without a
voice of its own under it.

## PDD record

Prompts edited by hand with code and tests: `prompts/hands/fx_handoff_Python.prompt`,
`prompts/hands/audition_transition_Python.prompt`. No `pdd intent apply`, sync or
semantic certification was run or is claimed.
