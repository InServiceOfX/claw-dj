# Intent: Stems page: analyze the picked vocal and instrumental

<!-- pdd-intent-id: stems-page-analyze-the-picked-vocal-and-instrume-aed9e928 -->
<!-- pdd-intent-sha256: aed9e9284c84f2bc954e4ff6856b9dce9b6b80729aca947e1e5014e8ab9f5234 -->

## Record

- Intent ID: `stems-page-analyze-the-picked-vocal-and-instrume-aed9e928`
- Kind: `add`
- Supersedes: none
- Approval ID: `stems-page-analyze-the-picked-vocal-and-instrume-aed9e928`
- Source kind: `inline`
- Source reference: `not applicable`
- Request SHA-256: `aed9e9284c84f2bc954e4ff6856b9dce9b6b80729aca947e1e5014e8ab9f5234`
- Project scope: `repository`
- Adoption scenario: `existing_pdd_change`

- Technology: `not stated`

## Original Request

> On the Stems page I picked a vocal and an instrumental that were never analyzed and Play together in Mixxx failed with "the vocal's tempo is unknown: no full mix of the same song lines up with it and there is no BPM for the acapella; pass --vocal-bpm". Example: Back To Life (A Cappella Intro Version) over 50 Cent's Outta Control instrumental; none of the Back To Life versions in my library has a BPM. We need to be able to do the metadata population thing on the Stems page just like the Analyze and enrich missing button on the Curate and Create the mix pages: one Analyze button for the vocal and instrumental I picked that also covers the full mixes of the vocal's song, gets BPM and key through Mixxx on its muted analysis deck, then fills the same lyrics, chroma, phrases and beat timing, shows progress lines while it runs, and refreshes the two lists when it finishes so the BPM and key show. When a plan or a play fails because a tempo or analysis is missing, the page says so in plain words and points at the Analyze button instead of naming a command-line flag. It never starts playback, and nothing is rendered.

## Must Stay Unchanged

- On the Stems page I picked a vocal and an instrumental that were never analyzed and Play together in Mixxx failed with "the vocal's tempo is unknown: no full mix of the same song lines up with it and there is no BPM for the acapella; pass --vocal-bpm".
- It never starts playback, and nothing is rendered.

## Examples

- We need to be able to do the metadata population thing on the Stems page just like the Analyze and enrich missing button on the Curate and Create the mix pages: one Analyze button for the vocal and instrumental I picked that also covers the full mixes of the vocal's song, gets BPM and key through Mixxx on its muted analysis deck, then fills the same lyrics, chroma, phrases and beat timing, shows progress lines while it runs, and refreshes the two lists when it finishes so the BPM and key show.
- When a plan or a play fails because a tempo or analysis is missing, the page says so in plain words and points at the Analyze button instead of naming a command-line flag.

## Candidate Product Areas

- Plans one vocal-over-instrumental layer from read-only analysis.
- Performs a brain.stem_layer_plan plan live through the Mixxx control API.
