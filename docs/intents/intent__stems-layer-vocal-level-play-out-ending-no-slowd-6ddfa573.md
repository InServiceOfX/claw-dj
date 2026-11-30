# Intent: Stems layer: vocal level, play-out ending, no slowdown after the vocal

<!-- pdd-intent-id: stems-layer-vocal-level-play-out-ending-no-slowd-6ddfa573 -->
<!-- pdd-intent-sha256: 6ddfa573b17d4979f0d4ff2ea26db124827d59adaf4983f83e38f9d1aef002a2 -->

## Record

- Intent ID: `stems-layer-vocal-level-play-out-ending-no-slowd-6ddfa573`
- Kind: `add`
- Supersedes: none
- Approval ID: `stems-layer-vocal-level-play-out-ending-no-slowd-6ddfa573`
- Source kind: `inline`
- Source reference: `not applicable`
- Request SHA-256: `6ddfa573b17d4979f0d4ff2ea26db124827d59adaf4983f83e38f9d1aef002a2`
- Project scope: `repository`
- Adoption scenario: `existing_pdd_change`

- Technology: `not stated`

## Original Request

> On the Stems page, when I play a vocals-only track over an instrumental live in Mixxx, finish three things. First, let me set how loud the vocal is against the instrumental, in dB, for that play: left blank it uses the level the planner works out today, and the page remembers the last number I used. Example: the UGK and OutKast Int'l Players Anthem a cappella over Wham!'s Careless Whisper instrumental sounded right to me with the vocal 4 dB under the instrumental for the whole song and 7 dB under for a short excerpt; the planner's own level, about 2 dB over, was too loud. Second, give me a choice of ending: fade the instrumental after the vocal's last word as today, or let the instrumental keep playing at the same level and tempo to the end of its own recording with no fade, so the result stands as its own remix. Third, fix the slowdown at the end: when the vocal track runs out before the layer ends, the instrumental is dragged about 3 percent slow because it is still being steered at a stopped vocal deck (I measured 77.9 down to 74.4 BPM). From the vocal's last word the instrumental must hold the tempo it had been running, and the "held the snares within" figure must count only the time the vocal was sounding. The dry-run plan must say which level and which ending it will use. Nothing is rendered; it stays live in Mixxx.

## Must Stay Unchanged

- From the vocal's last word the instrumental must hold the tempo it had been running, and the "held the snares within" figure must count only the time the vocal was sounding.
- The dry-run plan must say which level and which ending it will use.

## Examples

- On the Stems page, when I play a vocals-only track over an instrumental live in Mixxx, finish three things.
- Third, fix the slowdown at the end: when the vocal track runs out before the layer ends, the instrumental is dragged about 3 percent slow because it is still being steered at a stopped vocal deck (I measured 77.9 down to 74.4 BPM).

## Candidate Product Areas

- Performs a brain.stem_layer_plan plan live through the Mixxx control API.
- Plans one vocal-over-instrumental layer from read-only analysis.
- The single plan-aware entry to mix composition, callable from both the GUI and the CLI so the two cannot produce different artifacts.
