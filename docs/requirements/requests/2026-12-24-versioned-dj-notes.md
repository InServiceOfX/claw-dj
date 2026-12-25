# Versioned DJ notes that agents, the editor and Build pick up

Received: 2026-12-24, about 20:10. Action: add (new feature, plus the notes
themselves), and record a verdict on five transitions. Affected accepted
intent: `user_stories/story__when_i_add_a_song_note_i_control_how_that_recording_is_played.md`,
`user_stories/story__when_a_track_opens_with_a_skit_i_skip_it.md`,
`docs/requirements/backbeat-start-safety.md`. Status: done; merged to `master`
on 2026-12-24 at Ernest's word, not pushed. **Nobody had heard a mix built this
way by then.** The notes are in Ernest's library; his real mix was not rebuilt.

## Original intent (exact)

> tbh I like all the 5 transitions where you used the echos, even where it's
> not perfect, it's fine, largely because the backbeat matching is great: [the
> audition logs] BUT i'm gonna look through the mix plan on the GUI and start
> eliminating the "duplicates". ALSO, I feel like we should version the DJ
> notes with mostly manually sourced (i.e. me, listening by ear) for "cues"
> important timepoints, like for example Who Shot You by Biggie we wanted to
> "remove" the interlude in the middle. So major new feature for the claw-dj
> repo: we version the DJ notes and we allow for the AI agent AI harness, yes,
> as a user, I want my AI agent, AI harness to read through any new DJ notes
> and if locally there's the song for it, to add those DJ notes and to follow
> those guidelines for the different time points, etc. as recommended
> guidelines (there will be times and flexibility to "break them" but not
> often). So as a user, I'd like to version these DJ notes and have my AI
> harness and the "GUI" to "pick" up on new DJ notes and add them. Given that,
> For this song: Nas — Affirmative Action (Remix Edited Version)(feat. Foxy
> Brown & AZ) everything from 0:00 to 0:19 can be skipped, you'll want to
> include how Foxy Brown says check it and the chords that play right at 0:19,
> for this: Nas — Affirmative Action (feat. AZ, Cormega & Foxy Brown) from
> 0:08 you can start blending the melodic harmony into a softer blend that
> might be interesting, and then 0:26 the guitar string starts so you could
> start blending there as well, or start from 0:08 and do a long blend with the
> song before, For AZ — Sugar Hill (Remix) from 3:36 to the end is this weird
> instrumental which we absolutely DO NOT want in a mix at all. ABSOLUTELY. it
> just doesn't work. from 3:27 it's already silent so you would've wanted to
> blend or mix or transition out beforehand. for LL Cool J — Imagine That the
> song really starts at 0:03 you don't want that first "boom" at 0:00 and then
> percussions start at 0:09 that's almost a better place to start blending in
> in fact matching that first bass hit. LL Cool J — Paradise (Feat. Amerie)
> 02:47 is the start of one of my favorte LL Cool J verses, ends about 03:26
> 02:47 to 03:26 is LL Cool J's verse, and in there, 02:52 to 02:57 is one of
> my favorte rhymes, might be worth trying to experiment repeating that verse
> at least once more, but be delicate, be judicious, careful, also fine to just
> play as is. Ordering note: Make It Hot LL Cool J · Mr. Smith can you play
> that with the other song(s) that use that same beat, I believe it's "I Like
> It DeBarge · Best Of" and I want it all, this one " I Want It All feat. Mack
> 10 Warren G · I Want It All [by Hillside]" And ordering can you play these 2
> songs together either before or after: DJ Premier — Shyne - The Gang (Feat.
> Foxy Brown) (maybe this one be after) with this one: Raekwon — Verbal
> Intercours (feat. Nas & Ghostface Killah) For this song: The Firm — Executive
> Decision the percussion and beat really starts at 0:14 maybe a little before
> like at 0:13, we really don't want the instrumental harmony from 0:00 to 0:13
> please don't mix that please (strong DJ note). For this song: Nas — The
> Message that instrumental from 0:00 is so iconic we definitely want to blend
> in from 0:00 or just start there at 0:00. For this song: Dr. Dre — Deep Cover
> (feat. Snoop Doggy Dogg) 00:16 is the start of the VERY ICONIC, very famous
> bass line, bass string, please start blending or playing from there and not
> before please. Also please pair this song (play this song before, most of the
> time) with this one: Big Pun — Twinz (Deep Cover 98) feat. Fat Joe and this
> one we want to start blending from 0:00 because Big Pun's first verse is
> iconic, famous, and well-known and incredible: Big Pun's verse starts at 0:09
> so start blending in earlier, like 0:00, from 0:25 to 0:30 Big Pun's
> literation, alliteration, is incredible, and a wonderful feat, it's worth
> repeating somehow if we had the technique, but just playing it through is
> great, worth it to maybe try to highlight the vocals by bringing up the
> treble and vocals high during that time. For this song: Mobb Deep — Give Up
> The Goods (Just Step) (Feat. Big Noyd) the beat starts at 00:06 you can skip
> and NOT play anything before i.e. 0:00 to 00:06 we kind of don't wanna play.
> For this song: Jay-Z — Can't Knock The Hustle (feat. Mary J. Blidge) (I just
> added it): 0:42 the beat starts and that start is iconic. ALL the monologue
> before, PLEASE remove, please don't play at all. For us the song starts at
> 0:42. Ordering note: Could you play Isaac Hayes — The Look Of Love next to
> Jay-Z — Can I Live and could you play this song: Jay-Z — Regrets towards the
> end of the mix please? Also is there some way to pair together these songs?
> Kool G Rap — Take 'Em To War (Feat. B1 & MF Grimm) and Lloyd Banks — Take 'Em
> To War (Feat. Tony Yayo) ? For this song: Ghostface Killah — Iron Maiden
> (Feat. Raekwon & Cappadonna) this isn't a strict rule, but try to blend from
> 00:53 because from 0:00 to 00:53 it's just speech, it's just a dialogue,
> spoken dialogue that could be skipped

## What it means

- **Verdict.** All five echo transitions of `hip-hop-anthology-vol-01` (36, 52,
  53, 68, 99) are heard and liked. The reason he gives is the backbeat. He
  posted logs of four; 53 is covered by "all the 5".
- **DJ notes live in git**, mostly from his ear, and reach any computer that
  has the song: by an agent, by the editor, or by a command.
- **Strong recommendations.** An agent may break one, rarely and for a reason
  it can name. His own words for some songs are stronger ("ABSOLUTELY",
  "please don't play at all", "strong DJ note"), so a note has a strength.
- **He is removing duplicates by hand in the editor.** Nothing here touches his
  plan, and no agent does it for him.

## Where the notes live and how they get used

`dj_notes/*.toml`; the format and commands are in `dj_notes/README.md`.

| Step | What does it |
|---|---|
| Read and check the files | `brain/note_files.py` |
| Find the songs here, add, remove, save | `brain/shared_notes.py`, `python -m brain.shared_notes ...` |
| The editor's panel (1 · Curate set) | `brain/api/api_dj_notes.py`, `brain/web/dj_notes.js` |
| Starts, limits, skips, passages to play in full | the song's library DJ note, which Build already reads |
| Songs together, songs near the end | `brain/order_constraints.py`, `with_dj_notes` |
| Rules for every agent | `AGENTS.md`, "DJ notes" |

Choices worth knowing:

- **Matched by artist, title and length** within 0.35 s. A second is too much:
  two albums carry Deep Cover, 0.5 s apart in length, and its bass line falls
  0.95 s apart. A copy somebody compared gets its own entry with the shift.
- **Added to the song's existing note**, not to a new place, because the
  planner, the editor and every agent read that note already. His own typed
  text stays below, and his own settings win.
- **Never forced back.** A note he edits or takes out on a computer stays so.
- **Order notes are followed unless a bunch in the mix says otherwise**, and
  each can be switched off for one mix.
- **The first bass hit, the first kick.** Where he gave a rounded time, the
  file was measured and the start put on count 1 or on the pickup into it. The
  measurement is written beside his words, never in place of them.

## What was added

58 songs and 10 order notes: everything in the message, the older ear facts
(Who Shot Ya, G.O.D. Pt. III, My Downfall, Warning and others), and the 35
notes that so far lived only in his library.

Two things followed from it:

- **Build now settles one-count misses.** Removing duplicates means a new
  Build, and Build drops hand edits, the 51 one-beat fixes included. So Build
  ends with the second snare read (`brain.backbeat_check.settle_new_build`).
  It was right on all 21 of the 27 judged blends it could call. A start that a
  note chose never slides; the outgoing song leaves a beat earlier instead.
- **An echo handoff gets eight beats to prepare, not two.** His first try of
  transition 36 stopped with "source-clock fade anchor already missed". The
  last checks took about 1.1 s, up to 0.4 s more when the songs had to come
  from the drive, against 1.4 s allowed.

## Evidence (silent; nobody listened)

- **Trial Build** on a copy of his plans, library and measurements, 189 songs,
  "Mix to listen", no model: every start and limit he asked for landed. Album
  Affirmative Action 0:07.09, its remix 0:18.77, Imagine That 0:09.86,
  Executive Decision 0:13.54, Deep Cover 0:16.28, Twinz and The Message 0:00,
  Give Up The Goods 0:06.23, Can't Knock The Hustle 0:42.98, Iron Maiden
  0:54.15. Sugar Hill (Remix) is out before 3:20. Paradise plays his verse to
  the end. Every pair is together except Can I Live.
- **Snares in that trial:** 188 blends; 129 together, 47 of them after a one
  beat move; none known to be apart; 57 the second read cannot call, marked
  "check by ear".
- **On the decks**, main level at 0: transition 36 was ready 7.9 beats ahead
  and entered on its beat; two forced refusals landed on their planned beats.
- **His library:** 44 notes added after a backup; all 35 typed notes unchanged
  word for word, every other column identical, integrity check clean.
- **Tests:** 1,166 Python tests pass, 4 skipped. No Rust change.

## Limits and what is not claimed

- No listening verdict on any newly built blend.
- **The Look Of Love is not in the set**, so it cannot sit beside Can I Live
  until he adds it. The note waits and says so.
- **The five echo transitions each join two versions of one song.** When he
  removes the duplicates, they go. The setting can be used on other pairs.
- **Not possible yet:** lifting Big Pun's vocals and treble, and repeating the
  rhyme in Paradise. Both are written in the notes as ideas.
- "Check it" at 0:19 of the Affirmative Action remix falls early in the blend,
  so it will be soft.
- An older library from July holds 57 more notes, most of them about one mix.
  They were not imported.
- PDD: the prompts, code and tests were edited by the agent and the edited
  prompts linted with `pdd contracts check --strict`. No `pdd intent apply`,
  sync or semantic certification was run.
