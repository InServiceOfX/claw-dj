# Intent: Stems layer: choose whose tempo to match, or a compromise

<!-- pdd-intent-id: stems-layer-choose-whose-tempo-to-match-or-a-com-70ebcbb8 -->
<!-- pdd-intent-sha256: 70ebcbb8478734dcba0c0266ff8ac931b263d9aea7b921ba00453dd7352b9c20 -->

## Record

- Intent ID: `stems-layer-choose-whose-tempo-to-match-or-a-com-70ebcbb8`
- Kind: `add`
- Supersedes: none
- Approval ID: `stems-layer-choose-whose-tempo-to-match-or-a-com-70ebcbb8`
- Source kind: `inline`
- Source reference: `not applicable`
- Request SHA-256: `70ebcbb8478734dcba0c0266ff8ac931b263d9aea7b921ba00453dd7352b9c20`
- Project scope: `repository`
- Adoption scenario: `existing_pdd_change`

- Technology: `not stated`

## Original Request

> On the Stems page, once a pair is picked, as a user I want the option to analyze it. And then if the tempo is too far away that's ok: as a user give me the option on the GUI to choose either match the tempo of the vocals-only track, or match the tempo of the instrumental, or "compromise" (find a middle tempo to play each at). Example: Back To Life (A Cappella Intro Version) at 100.9 BPM over 50 Cent's Outta Control instrumental at 93.0 BPM was refused with "tempos too far apart for a clean layer: vocal 100.9 vs instrumental 93.0 BPM (+8.6%); pick a closer bed". With match vocals the instrumental plays at 100.9; with match instrumental the vocal plays at 93.0; with compromise both play at about 96.9. Matching the vocal's tempo stays the default, as today. The dry-run plan says which tempo each track will play at and by how many percent each is moved, and warns in plain words when a track is moved more than 8 percent, instead of refusing. Keylock stays on so the pitch does not change, the snares still line up, and nothing is rendered.

## Must Stay Unchanged

- None stated.

## Examples

- The dry-run plan says which tempo each track will play at and by how many percent each is moved, and warns in plain words when a track is moved more than 8 percent, instead of refusing.

## Candidate Product Areas

- Plans one vocal-over-instrumental layer from read-only analysis.
- Performs a brain.stem_layer_plan plan live through the Mixxx control API.
- ROUTES registered by playlist_editor.make_handler: GET /api/stems (?kind=vocals|instrumentals&q=&refresh=1) -> PlaylistApp.stem_list...
- Vanilla ES module for the Stems page's analysis and live-layer controls.
