# Allow earlier incoming Say I audition

Ernest requests --incoming-lead-beats 10 or 12. Expand preview/native bounds
from 0..8 to 0..16 inclusive, without cue/tempo/grid or saved plan changes.
At 16-beat outgoing fade/100BPM, lead10 starts incoming at 3.6s, lead12 at
2.4s, lead16 at 0s; 16 is the earliest supported start, not before fade epoch.
Incoming channel fade remains independent, 16..64 beats; deliberate overlapping
source beds, no sync/seek/nudge. Existing crossfader behavior/routing applies.

Ernest supplied one completed .75/lead8/fade32 log twice (identical, do not
count as independent runs), and a completed .75/lead8/fade28 log. These show
transport completion, not acceptance of sound, new lead, full set or reliability.
Another .70/lead8/fade36 aborted with FX filter ack 890.2ms (RTT882.7,
dispatch7.5), despite earlier worker mitigation. Native FX updates still use
GUI owner thread and may stall; precise cause unproven. 50ms deadline retained;
no retry-until-success, playback or full mix recommended. Mixxx cleanup reports
restoration but individual failure under outage cannot be guaranteed.

Tests exercise lead10/12/16 exact native start and 32beat rise, >16 refusal
and disconnected plan preservation/dry-runs; release rebuilt. Plan hash remains
c277a249dae8fa0e8bc03cfc87df6877f7966cc036b7cf86fc18d8b3f2b295b1.
No source/library/grid changes or plan versions/commits/pushes. PDD read-only
intake /tmp/clawdj-lead12-intent.json; existing repository-id blocker remains.
