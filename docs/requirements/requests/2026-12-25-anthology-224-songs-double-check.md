# Build the anthology from 224 songs and double-check every transition

Received: 2026-12-24, about 23:37. Action: modify (the backbeat check), and
operate (merge, clean up, build). Affected accepted intent:
`docs/requirements/backbeat-start-safety.md` (SR1 to SR7, extended there as
BL1 to BL6), `docs/requirements/requests/2026-12-24-versioned-dj-notes.md`.
The six videos he sent five minutes later are a request of their own:
`2026-12-25-voice-over-the-next-beat.md`. Status: built, settled and merged, with
the whole plan in place since 2026-12-25; **nobody has heard the new mix.**

## Original intent (exact)

> yes please merge into master and delete the 212 leftover test bunches please.
> I did this: [restart the editor; take out the duplicates; add The Look Of
> Love; press Build with Mix to listen] could you also take a look and double
> check the transitions that got built? Playing transition 170 of 188 · tail LL
> Cool J — Loungin (Feat. Total) → The Firm — Firm Family · smooth_blend · 32
> beats this transition from loungin to firm family is off by 1 count. can you
> "bunch" Deep Cover (feat. Snoop Doggy Dogg) with Twinz (Deep Cover 98) feat.
> Fat Joe immediately after? also Dead Presidents II comes after The Message
> also in the GUI I added many additional songs, please help me build the mix
> plan for this

On 2026-12-25 he was asked about the merge, the last five timing fixes and adding
the new Message → Dead Presidents II note to his song library:

> yes please merge those 2 branches into master please and yes put the last 5
> timing fixes into that plan please. no need to add the new Message - > Dead
> Presidents II note to song library this ordering is just specific to this
> hip-hop-anthonology-vol-1 mix plan

## What was found

- **The mix he played was built by the old editor**, which was still running
  the code from before the merge. Loungin → Firm Family there has the snares
  half a musical beat apart (Firm Family's grid counts twice per beat). The
  check calls that blend apart now. In the new order the two songs are no longer
  neighbours.
- **Why blends come close and still miss.** Five causes, each measured:
  1. the snares sit one whole count apart (the planner had them on the wrong beat);
  2. the beats themselves do not meet, because Mixxx's beat lines lie 70 to 360
     ms beside the music in that stretch of one song. No whole-count move can
     repair that, which is why such a blend stays "so close";
  3. nobody could tell, because the beat model hears no clear bar there;
  4. a full mix started 8 of 12 blends a bar early or up to two bars late, so
     what was measured was not what played. Auditions did better: 4 of 18 began a
     bar late;
  5. a part-of-a-beat nudge landed about 60 ms short of what the plan asked.

## Acceptance examples

- Two songs whose beats fall 145 ms apart, where the beat tracker and the
  songs' own hits agree on the distance: the incoming song plays that much
  earlier. Cherry Pie → Paradise measures 147 and 145 ms; Ernest had chosen 140.
- Only the tracker hears it (Black Nostaljack → 22 Two's: the tracker says 65 ms,
  the hits say 14): nothing moves and the blend is marked "check by ear".
- A song that plays half a beat beside its lines (Coming Of Age, Coolie High,
  Welcome To The Terrordome): with the drums heard alone, the snare is at least 4
  dB louder between Mixxx's lines than on them, so the song is moved by that half
  beat. Where two nudges fit, the one that also puts snare on snare is taken.
- A blend the beat model cannot call: the drums of those few seconds are
  separated once and heard alone. When they are not clear either, an ear decides.
- The full mix starts each plain blend on the very beat the plan names, however
  long the next song took to load. A ride locked by ear is counted as before.
- The outgoing deck stops by itself on the way: it is started again and the mix
  goes on.
- Play a passage, a start or a limit from a DJ note: unchanged by all of this.
- A song that is over before its blend out would start is named by Build and in
  the editor's order notes.

## Decisions

- **Who may move a song.** Two measurements for a part of a beat; the rules for
  whole beats stay as they were (SR1 to SR5). A nudge is measured and never
  described as heard or approved.
- **On a mix that is already built** SR7 forbade changes. `backbeat_check
  --settle` is an explicit command for one that nobody has heard yet, and it
  keeps a copy. `--write` stays the careful one for a mix that has been heard.
- **The nudge limit** goes from 250 to 450 ms, half a beat at 67 BPM.
- **One nudge by hand**, 212 For Da Brothaz → Biggie: the old song's outro
  drifts 0.8% off its grid, so the tracker cannot follow it and the check leaves
  it alone. Its hits and its drums heard alone say 107, the tracker read over a
  longer stretch 144; it got 125. It stays marked "check by ear".
- **Order.** Deep Cover → Twinz was already a note. The Message → Dead Presidents
  II was written down as one too and taken out again at his word: it counts in this
  mix only, where the bunch Album Intro → The Message → Dead Presidents II holds it.

## Done

- Merged and deleted what he named; a copy of the library from before is in
  `Data/claw-dj-backups/library-before-test-bunch-cleanup-2026-12-24/`.
- Built the real mix with "Mix to listen": 224 songs, 223 blends. Every start,
  limit and passage from the notes holds, and every pair and order note but the
  ones his selection leaves out.
- One song is missing from it: Method Man, Donald Trump (Skit). It lasts 11
  seconds, and its blend would have started at 22.5. Build says so now.
- Settled it twice over: 205 of 223 blends measure together, 11 songs nudged by
  the check and one by hand, none known to be apart, 17 for his ear: 21, 94, 97,
  113, 114, 122, 124, 130, 153, 154, 183, 186, 187, 190, 193, 211, 212. One is
  not judged (1, a start he chose).
- **Two versions of the plan** until the merge, because his command runs `master`.
  Both are in `Data/claw-dj-reviews/anthology-224-2026-12-25/`:
  - `live.json`, everything the older player could do. Five blends (87, 147, 148,
    161, 212) were still exactly as Build made them, because they need a nudge
    that player refuses or gets wrong;
  - `complete.json`, with those five as well: in place since the merge.

## Checked with something that is not part of the check

The drums of all 222 beat-locked blends were separated and laid over each other
on a two-beat cycle, kick on kick and snare on snare, without using the tracker,
the planner or their verdicts.

- On the 28 blends Ernest had judged it made 20 sure calls and agreed with his
  ear on 18. The other two (Feenin' → Highway, Highway → Right And..., October 15)
  measure together by every method; the run itself may have slipped then.
- On the settled mix it made 129 sure calls: 124 together, 2 a beat apart, 3 a
  part of a beat. The five were looked at one by one, and none was moved. 14 has
  no snare in the new song's opening, so there is nothing to compare. 93 is a run
  of sixteenths around the beat. 147 is together in both halves of the blend when
  they are read on their own, 36 and 222 in one of them.
- It exposed 9 and 87, which the rules now catch themselves, and 212.
- It can be fooled by a song without a snare, so it stays a test and moves
  nothing. Scripts and results:
  `Data/claw-dj-reviews/anthology-224-2026-12-25/`.

## PDD record

Prompts edited by hand together with code and tests:
`prompts/brain/plan_mix_build_Python.prompt` (BACKBEAT-SECOND). The checker, the
beat lines, the hits, the drums-only read and the runner have no prompt. No `pdd
intent apply`, sync or semantic certification was run or is claimed.
