# Liora's three websites for track digging

[@itslioramusic on TikTok](https://www.tiktok.com/@itslioramusic/video/7707375157072973087)
· 1:43.333 · analyzed from Ernest's download

Liora presents three ways to start from a song you already like. Her post
caption frames them as supplemental digging tools. The download supplies
the spoken tutorial and phone-screen evidence. The public post page was
unreachable during review.

## Source and evidence

- Workspace archive `Data/Public/tiktoks/itslioramusic-7707375157072973087/`
- Original `itslioramusic-three-track-digging-websites-7707375157072973087.mp4`
- SHA-256 `7d78d7556e2d2d845b65e6b0320ad50d29ddb98505cb5caef4ed8303de359ba5`
- [Timestamped transcript](transcript.md)

| Frame | What the clip shows |
| --- | --- |
| [0:02](screenshots/002.0s.jpg) | The goal is track selection and discovery. |
| [0:10.5](screenshots/010.5s.jpg), [0:19](screenshots/019.0s.jpg) | DigDeeper and the seed-track search. |
| [0:26](screenshots/026.0s.jpg), [0:31.5](screenshots/031.5s.jpg) | Similar tracks and actions to preview or save. |
| [0:38](screenshots/038.0s.jpg), [0:46](screenshots/046.0s.jpg) | Tunebat and its track results. |
| [0:51.5](screenshots/051.5s.jpg), [0:57](screenshots/057.0s.jpg) | Harmonic mix suggestions and candidate rows. |
| [1:03](screenshots/063.0s.jpg), [1:08.5](screenshots/068.5s.jpg) | Search seeds and filters. |
| [1:15](screenshots/075.0s.jpg), [1:25](screenshots/085.0s.jpg), [1:38](screenshots/098.0s.jpg) | Chosic seed search, target-profile controls and results. |

## Transfer to claw-dj

| Tool | Best use |
| --- | --- |
| [DigDeeper](https://digdeeper.fm/about) | Find production textures similar to a seed by audio. The current official description focuses on electronic music, so try it for club edits and dance R&B and check coverage before relying on it for rap deep cuts. The provider now advertises a free tier alongside Pro. |
| [Tunebat](https://tunebat.com/advanced) | Use key, BPM and energy as rough constraints when a transition has an open slot. Confirm the exact edit and actual beat count from the local recording. |
| [Chosic](https://www.chosic.com/playlist-generator/) | The clip's seed and profile sliders are useful for discovery by vibe and for surfacing more instrumental options. A high instrumentalness score cannot establish the actual intro length or whether the needed passage is free of vocals. |

A useful track-digging workflow is to start from a known-good seam and write
down what is missing. For example, find a 90–96 BPM dance-R&B candidate with
a four- or eight-bar intro, a clear snare and a groove that can follow the
outgoing drums. Use one seed and one constrained search, shortlist plausible
tracks, then resolve the exact DJ edit or instrumental in the local catalog.
Reuse the library and stem lookups and the existing transition audition to
confirm the incoming cue, vocal pickup, BPM convention and backbeat. Record
which source suggested the candidate and which recording passed. Discovery
suggestions can feed curation before they influence any DJ plan.

## Proposed workflow for the selected volume

Saved for later on 2026-11-29. When work resumes, start with local recommendations
and saved pairings, then add pasted shortlists. Consider an automatic provider
lookup only if a documented free option becomes available.

The playlist editor already has **Suggest blends**. It ranks library candidates
against the enabled set and shows which set member each candidate matched.
With one analyzed song in the set, that song is the only reference. The
requested Library action would take the selected recording directly, even
while a different set is being edited.

- Open **Recommendations** on a song. Default to playable recordings on the
  active volume. Show whether each suggestion sounds similar, could mix well
  going from the seed into the candidate, or has already worked by ear.
- Accept a shortlist of artist, title and edition from a digging session.
  Match against the active collection. Show exact local recordings, possible
  alternate edits to review, and discoveries missing from this volume.
  Recheck availability when the volume changes or is rescanned.
- Save relationships for both local recordings and wishlist seeds. Keep
  recording identity, relationship type, direction where relevant, source,
  and listening notes. Merge repeat suggestions and retain each source.
- Keep the working catalog in local SQLite. Offer an opt-in, deterministic
  JSON export and import of selected relationships for Git, using portable
  recording identifiers and edition labels. Resolve local paths on import.

### Provider access checked on 2026-11-29

DigDeeper advertises a limited free browser workflow for sound-alike searches.
Tunebat directs API users to Songstats and its platform terms prohibit automated
collection. Chosic’s seed and filter workflow is documented in the screenshots
above. Its live generator returned HTTP 403 during this follow-up. We did not
verify a documented, free API for retrieving similar-song recommendations from
any of the three. Local scoring plus user-entered suggestions can support the
workflow independently. [DigDeeper](https://digdeeper.fm/) · [Tunebat API](https://tunebat.com/API/) · [Tunebat terms](https://tunebat.com/documents/tunebat-terms-of-service-new.pdf) · [Chosic generator](https://www.chosic.com/playlist-generator/)
