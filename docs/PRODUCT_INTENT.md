# Product Intent (PRD)

## 2026-11-18 — Fix timing transport, preserve the liked music

Explicit request to fix repeated .70/lead4/fade44 failures: repair GUI-thread
control transport, not50ms/30ms thresholds, cues, faders, FX strength or plan.
Dedicated runtime worker required; GUI-owned FX setters use high-priority events
and ACK only after application. No autoplay or repeat-until-pass. Idle timing
improved and synthetic tests passed; no active-playback certification. Restart
exposed saved AirPlay unavailable; ask human output rather than silently switch
speakers/HDMI. Plan hash/defaults and callout remain unchanged. See
[repair/evidence](requirements/requests/2026-11-18-combo1-control-worker-timing.md).

## Latest refinement — preserve liked combo1, expose audition controls
Human likes seam3 combo1 and requests more strength/earlier B entry/fade speed. Preview-only --fx-wet0..0.70, --incoming-lead-beats0..8, --incoming-fade-beats16..64; lead0 default separation stays, positive lead explicitly authorizes bounded foreground overlap without key/sync/cue nudges. Temporary CENTER orientations avoid an inaudible B or CF-cut A; restore on incoming CF side. Independent stream cleanup hardening and negative-bar validation accompany controls. Original full-plan JSON remains unchanged until a requested result is accepted. Repeated successful and failed attempts prove current musical feedback is distinct from unresolved122.7/118.8ms RTT reliability. No retries/wider50ms, playback/render/source changes or approval claims for new parameter combinations. Request2026-11-17-combo1-preview-controls.md.


## Current correction — rejected forced Say I overlaps (2026-11-17)
Ernest explicitly rejects both local seams' off-count/vocal-clashing/late-fade sound and ACK109.9/148.4ms failures. Do not force overlap, guess a half-beat jump, use an already naturally fading outro or call a software pass approval. Use earlier phrase candidates and outgoing Echo+HPF, gentle16+beat exit THEN gentle clean intro entry (no foreground bed overlap), preserve one-shot callout/unrelated seams. Real same-JSON short preview,50ms strict calibrated source-epoch automation; no playback auto-retry/no claim underlying API stalls fixed. Old approved-excerpt wet.50 preference is NOT approval of new seam/record. No recording/versions/commits/pushes. Current request:2026-11-17-rejected-say-i-handoffs.md.


## Latest authorized WIP scope — combo1 full-plan transition (2026-11-17)
Ernest now explicitly asks to USE combo1 as a transition in the named existing full mix (or a later alternate-song section), not just play an isolated accent. Apply outgoing-only Echo/HPF wet.50 to Say I instrumental -> full vocal, preserve the call-out overlay and other seams. Full mix uses a real dispatch; short exact-event preview, no song-length ride. .50 preferred/.55 optional/.60 excessive on the earlier excerpt; no genre-wide or two-track approval inferred. Combos2/3 off, second EQ video research-only. No recording/source or global-note edits/versions/commits/pushes. Spec/evidence: docs/requirements/requests/2026-11-17-combo1-full-plan-handoff.md. This explicitly supersedes older no-integration limitations, not transport/reliability caveats.


## Combo1 listening correction — stronger explicit wet trials, 2026-11-17

Ernest dislikes wet.20 and likes.35/.40 on the Say I excerpt; allow stronger
explicit trials up to.70, recommend.50 next, preserve default.20 and all other
settings/source/timing safeguards. Intermittent late ACKs remain unresolved and
must not be hidden by raising deadlines. Source tutorial is a phrase-end FX demo,
not proof of a two-song recipe; a handoff needs separate A/B authoring/listening.
No full-plan promotion. [Feedback/request](requirements/requests/2026-11-17-combo1-stronger-wet-and-transition-context.md).

## Say I WIP — human call-out role / individual combo auditions, 2026-11-17

Ernest explicitly authorizes direct edits to the named Christina Milian/Cool & Dre
experiment plan, without saved versions until requested. The short Say I (Call Out)
is a one-shot overlay over another recording, never a standalone foreground song.
Preserve originals, hard notes and unrelated handoffs; try the three existing
combos one at a time, beginning with echo+HPF. No automatic approval or global
library-note changes. [Current request](requirements/requests/2026-11-17-say-i-callout-and-combo-one.md).
Runtime/actual failed-live evidence: plan `authoring/README.md`; no successful
baseline or combo1 listening verdict yet.

## Three DJ combos as empirical experiments — authorized 2026-11-17

Ernest authorizes the three Phil Harris combos as opt-in original-source Mixxx
experiments for hip-hop/R&B, with parameterized iterations and matched baselines.
A tutorial or genre comment is a hypothesis, not listening approval. Preserve
existing mixes, source restrictions, normal gentle fades and originals; no
automatic plan promotion or recording. A second 16-bar EQ-blending reference is
research-only in this pass. Source intent:
[original request](requirements/requests/2026-11-17-phil-harris-three-combos.md),
[authorization/empirical clarification](requirements/requests/2026-11-17-phil-harris-eq-reference.md)
and `intents/intent__users-ernestyeung-openclaw-workspace-data-public-e6818f63.md`.
Experiment guide: [EXPERIMENTAL_FX_COMBOS.md](EXPERIMENTAL_FX_COMBOS.md).

## One-shot first pass and continuing agent refinement — accepted 2026-10-06

A casual listener selects songs, feel and a DJ brain and presses Build mix plan
without writing direction. The provider attempts an order review even for two
songs, using the effective feel and full DJ notes; it may keep a good optimized
order. Invalid proposals/provider failures retain local planning with visible
notes. Existing musical safeguards and approved measured techniques apply;
arbitrary new measurement/approval generation remains future work. Build is a
reviewable first pass and never starts audio or guarantees subjective taste.

An experienced DJ can continue the same named plan with any repository-capable
agent/harness. Track/transition edits carry revisions and attribution; CLI Build
offers provider, optional direction and an optional reviewed base revision.
Authored performances remain protected. Review changes through Arrange Refresh.
Stories: story__one_shot_mix_without_direction.md and
story__refine_current_mix_with_any_agent.md. Guide: [MIX_WORKFLOW.md](MIX_WORKFLOW.md).
Approval history: intents/intent__one-shot-mixes-and-agent-refinement-of-the-curre-3dc013eb.md.

## Advanced generic mix builder — accepted 2026-10-06

Ernest authorized implementation of the staged advanced techniques previously
recommended: same-song skips/re-entry and short-intro extension, measured
sample/source unison, then continuous instrumental support with independent
decks and monitoring. The generic builder may choose these through an approved
local measurement recipe, preserving finalized foreground order/identity,
effective notes, source exclusions, verse/phrase timing and gentle faders.
Invalid or missing evidence retains the ordinary plan with an explanation.
Support remains one layer at a time; a foreground stays a full mix. Original
source playback, deck allocation, drift monitoring and cleanup use the existing
native performance executor. Build never starts audio and authored plans remain
protected. The recipe is part of plan revisions. Synthetic tests do not replace
audible approval of a new musical arrangement. Exact request history:
docs/intents/intent__evidence-gated-advanced-techniques-in-the-generi-7ab3a6e9.md.

This current product-intent record is maintained by `pdd intent apply`.
Each accepted change links to an immutable intent event.

<!-- pdd-intent-entry:through-the-browser-gui-http-127-0-0-1-8787-cura-88023c99:start -->
## Preview a track quickly from the browser GUI

- Intent event: [`docs/intents/intent__preview-a-track-quickly-from-the-browser-gui-88023c99.md`](intents/intent__preview-a-track-quickly-from-the-browser-gui-88023c99.md)
- Change kind: `add`
- Scope: playlist GUI (not Mixxx hands)

> From `#curate` and `#mix`, preview a library track in the same browser tab with the native HTML5 audio element. Do not use Mixxx for this listen, do not require a browser plugin, and do not stream files that are not already in the loaded library index.
<!-- pdd-intent-entry:through-the-browser-gui-http-127-0-0-1-8787-cura-88023c99:end -->

<!-- pdd-intent-entry:portable-music-collection-no-hardcoded-volume-la-288cef1d:start -->
## Portable music collection: no hardcoded volume label, safe availability, deferred relative identity

- Intent event: [`docs/intents/intent__portable-music-collection-no-hardcoded-volume-la-288cef1d.md`](intents/intent__portable-music-collection-no-hardcoded-volume-la-288cef1d.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_project_adoption`
- Technology: `not stated`

> claw-dj must not hardcode a volume label or machine-specific mount prefix in code or configuration defaults. The user's music collection lives on an external USB stick that they specify; each machine resolves where that collection is currently mounted, and scan roots stay user-specified relative to it. Record the collection's mount base and a stable collection id in the library index so identity is re-derivable without reading code. Track identity remains the absolute file path for now; because of that, the volume label is part of the collection contract and a replacement volume must be named identically, which must be documented. A root that exists but suddenly returns no files must not mass-mark its tracks unavailable and orphan their enrichment and human dj_notes; an unmounted collection must never be read as deleted. Initial metadata population stays available three ways (command-line script, GUI Check-new-music button, and agent-run) with the same result, and must never re-read tags for already-indexed unchanged files. If track identity is ever migrated to collection-relative paths, the stored keys and the scan's identity function must change atomically, and a partial migration must fail loudly rather than silently duplicate rows or drop lookups.
<!-- pdd-intent-entry:portable-music-collection-no-hardcoded-volume-la-288cef1d:end -->

<!-- pdd-intent-entry:i-need-a-way-to-plan-out-multiple-mix-plans-that-fe78e160:start -->
## I need a way to plan out multiple mix plans that can be "work in...

- Intent event: [`docs/intents/intent__i-need-a-way-to-plan-out-multiple-mix-plans-that-fe78e160.md`](intents/intent__i-need-a-way-to-plan-out-multiple-mix-plans-that-fe78e160.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_project_adoption`
- Technology: `not stated`

> I need a way to plan out multiple mix plans that can be "work in progress" and easy way to switch between existing mix plans i'm still working on and then create new ones. Once I've chosen a mix plan I want to work on (of course each mix plan will be "colloqujially" named such as the "2001 expanded 25th anniversary mix" or the "Notorious BIG tribute mix" , I want to be able to easily add and remove songs and also easily work with a LLM or whatever to add dj notes on transitions, adjust transitions and effects bujt through speaking with an LLM, like we could load the mix plan, but when changes gets made by an AI agent harness or something like you hermes-agent, or cluade, codex, I can press "refresh" and see the refreshed order of the songs and transitions between each in a nice GUI way. Also, I wanna specify like 2, 3, 4, or some small n number of songs should be "bunched together", should follow an exact order, transition between them, because they sound very good with each other and be able to move them all together as a "unit". Should we have another tab for this page in http://127.0.0.1:8787/#curate because right now we only have 1 · Curate set
> 2 · Create the mix at the top of the GUI. I'm really surprised the claude session I had on my Macbook Pro right before starting up this session again didn't already implement or start to implement this feature, but now please help me. See if there was any mention of this effort in this repo: /Users/ernestyeung/.openclaw/workspace/repos/claw-dj
<!-- pdd-intent-entry:i-need-a-way-to-plan-out-multiple-mix-plans-that-fe78e160:end -->

<!-- pdd-intent-entry:when-build-mix-plan-runs-every-option-nemoclaw-o-a7c8af36:start -->
## When Build mix plan runs, every option — NemoClaw order, H Company...

- Intent event: [`docs/intents/intent__when-build-mix-plan-runs-every-option-nemoclaw-o-a7c8af36.md`](intents/intent__when-build-mix-plan-runs-every-option-nemoclaw-o-a7c8af36.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> When Build mix plan runs, every option — NemoClaw order, H Company order, and Feel only — must be free to reorder the finalized playlist as necessary so the mix blends and sounds as good as possible. The order in which the user selected tracks is not a required playback order; the user is only declaring which songs are available for the mix. An LLM may be used to interpret natural-language ordering constraints, but mix-quality ordering itself must not require an LLM and must work in every mode. Preserve every available track exactly once unless the user explicitly requests a subset, and preview the resulting order before Start mix. H Company planning-only ordering must not require or start a local desktop bridge.
<!-- pdd-intent-entry:when-build-mix-plan-runs-every-option-nemoclaw-o-a7c8af36:end -->

<!-- pdd-intent-entry:when-scripts-start-sh-starts-claw-dj-mixxx-contr-18f454c0:start -->
## When scripts/start.sh starts claw-dj, Mixxx control API port 9995 is...

- Intent event: [`docs/intents/intent__when-scripts-start-sh-starts-claw-dj-mixxx-contr-18f454c0.md`](intents/intent__when-scripts-start-sh-starts-claw-dj-mixxx-contr-18f454c0.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> When scripts/start.sh starts claw-dj, Mixxx control API port 9995 is the preferred default, not a strict requirement. If a patched Mixxx instance is already running with its control API on another localhost port, discover that actual port, validate it with the Mixxx control API ping protocol rather than accepting an arbitrary open TCP port, reuse that Mixxx instance, and propagate the selected port consistently to the playlist editor, Analyze & enrich, Start mix, and command-line live mix execution. Do not tell the user to quit a usable running Mixxx merely because it is not on 9995. Preserve an explicit port override as the highest-priority choice. If Mixxx is running without any reachable control API, report that distinct condition honestly; do not connect to an unrelated service or silently start a second Mixxx instance.
<!-- pdd-intent-entry:when-scripts-start-sh-starts-claw-dj-mixxx-contr-18f454c0:end -->

<!-- pdd-intent-entry:load-a-new-music-collection-from-a-chosen-volume-1830f5e2:start -->
## Load a new music collection from a chosen volume

- Intent event: [`docs/intents/intent__load-a-new-music-collection-from-a-chosen-volume-1830f5e2.md`](intents/intent__load-a-new-music-collection-from-a-chosen-volume-1830f5e2.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `bash, python, sqlite`

> I want to be able to mount a new Volume if on Mac OS, or similarly on Linux, with a bunch of audio files that is a new collection of music. I want to be able to do this 2 ways but both ways must achieve the same exact outcome:
>
> 1. Through the GUI, I can choose a new "Volume" (the GUI currently knows where the music is; that has to become choosable), and then the user has the option to do an initial "scan" and "metadata" population for the music there. A new sqlite database is likely needed, since the sqlite data is carried with the music collection, so it makes sense for the sqlite database to be per-volume. The GUI asks the user whether it is OK to scan and which "root" directories to use for the music collection, gives an estimate of how long it will take, and asks the user to confirm before proceeding.
>
> 2. A command line script (bash shell or Python) to run the same thing if the user prefers that.
>
> Finally, enough markdown file(s) should be provided so an AI agent can do this for the user when asked.
>
> We cannot and should not do the Analyze-and-Enrich-song step (lyrics, chromagraph, etc.) for all songs on the drive. But for the parts of that procedure that do NOT require an API call -- so we do not hit API limits and get banned -- anything else that can be done on all the songs to add metadata without an API call should be offered to the user as an option during this initial process.
>
> Also: when we do Analyze and Enrich songs, Mixxx asks for file permission for some songs and I have to manually click, whereas for other songs it happens automatically. I want to understand why, and to fix -- or ask the user for permission to fix -- these file permission problems before starting up Mixxx to find key and BPM data via Mixxx.
<!-- pdd-intent-entry:load-a-new-music-collection-from-a-chosen-volume-1830f5e2:end -->

<!-- pdd-intent-entry:if-you-re-able-to-scan-and-see-i-have-a-volume-c-a1c09a58:start -->
## If you're able to scan and see I have a volume called "Elements". In...

- Intent event: [`docs/intents/intent__if-you-re-able-to-scan-and-see-i-have-a-volume-c-a1c09a58.md`](intents/intent__if-you-re-able-to-scan-and-see-i-have-a-volume-c-a1c09a58.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `sqlite`

> If you're able to scan and see I have a volume called "Elements". In the GUI I have, http://127.0.0.1:8787/#curate is there a way to "switch" to the new music collection and restart "the scan" of the music collection for useful metadata? Also would need to create a new sqlite on the volume if it's not there. It's ok upon start.sh or start of GUI to default to the previously used music collection. so that start up isn't asking use which music collection. But help me implement ability to start a new music collection while saving the previous music collection "settings" if any.
<!-- pdd-intent-entry:if-you-re-able-to-scan-and-see-i-have-a-volume-c-a1c09a58:end -->

<!-- pdd-intent-entry:when-i-blend-i-match-the-snare-not-just-the-beat:start -->
## A blend matches the snare, not just Mixxx beat ticks

- Intent event: [`docs/intents/intent__when_i_blend_i_match_the_snare_not_just_the_beat.md`](intents/intent__when_i_blend_i_match_the_snare_not_just_the_beat.md)
- Change kind: `add`
- Story: [`user_stories/story__when_i_blend_i_match_the_snare_not_just_the_beat.md`](../user_stories/story__when_i_blend_i_match_the_snare_not_just_the_beat.md)
- Scope: mix planner + Mixxx runner

> Beatsync locking Mixxx beatgrid ticks is not a finished blend. The snares must hit together (usually 2 and 4 in 4/4, sometimes only 2 or only 4). After sync, jump the incoming deck one beat (`snare_align`) when the ear or high-confidence snare-phase analysis says the landing is one count off. Do not slide the incoming cue one beat later and do not treat outgoing ride length ±1 as the snare lock. If the user says a blend is still off by one, put `snare_align` on the incoming track and rebuild.
<!-- pdd-intent-entry:when-i-blend-i-match-the-snare-not-just-the-beat:end -->

<!-- pdd-intent-entry:refactor-build-mix-plan-and-preserve-the-curate--f4cf5bf3:start -->
## Refactor Build mix plan and preserve the Curate/Mix GUI

- Intent event: [`docs/intents/intent__refactor-build-mix-plan-and-preserve-the-curate--f4cf5bf3.md`](intents/intent__refactor-build-mix-plan-and-preserve-the-curate--f4cf5bf3.md)
- Change kind: `replace`
- Supersedes: `when-build-mix-plan-runs-every-option-nemoclaw-o-a7c8af36`
- Scope: `existing_pdd_change`
- Technology: `python` (corrected: PDD inferred `cpp` from "llama-cpp")

> # Request: Refactor Build mix plan; preserve the Curate and Create-the-mix GUI
>
> Ernest, 2026-09-30, after the Who Shot Ya three-model continuous mix
> (Grok 4.6, Claude Opus 5.5, GPT Astra 6) passed the backbeat/snare-parity
> stories. That code is the accepted base for this refactor.
>
> Status: proposed (awaiting meaning-level approval).
>
> ```text
> Now we're going to refactor the GUI. As a user I like to start here:
> http://127.0.0.1:8787/#curate I like the drop down for the mix plan to work on
> a previous mix or press New for a new one or to duplicate. I like how to check
> for new music automatically here: "New music 18058 new · 80 changed · 83177
> unchanged · 986 need tags Scanned folders: /Volumes/Elements/Music" and with
> the Check for new music button. Also I like how I can choose which "volume"
> would have my music collection, on this same page on here: Music collection
> ElementsMusic · /Volumes/Elements Known collections Use selected Start new
> collection… As a user I like how I can search for my music in the text field
> and click on buttons to easily add from Library into Enabled set. And also the
> Archive first button to toggle or not, and to clear a set. I also like the
> audio preview player built right in. I also like Finalize for Mixxx button on
> there too. There should be user stories for all of this, because I like all of
> this and we should preserve it. If we don't have a related, even remotely
> related user story, create it. So I'll press Finalize for Mixxx right now.
>
> http://127.0.0.1:8787/#mix on here i like how I can just press Analyze &
> enrich missing and see the log to see which files had gotten lyrics, the bpm
> and key from mixxx, and how I don't have to allow permissions for each and
> every song; we just assume given the volume then recursively all the songs can
> and should be accessible to mixxx. Now once I'm finished with Analyze and
> enrich I like how Build mix plan is ready.
>
> Now here's the part I don't like with Build mix plan. Despite selecting DJ
> show case for quick transitions to showcase the mixing ability of claw-dj, it
> doesn't adhere to some of our rule such as backbeat matching. And then for Mix
> to listen I don't like how it doesn't work consistently to blend nicely. Also,
> I find that Candidate playback order it's following too closely, during the
> first time to how the user chooses it from the first page, in Library and
> Enable, instead of choosing the best order to make the best blend. Also I'm
> not using H company's model at this point much, and I don't think it's the
> right model for it. Also Nemoclaw is too difficult to deploy and keep up. We
> should refactor this build mix plan. It's got to be LLM powered and if it's
> not yet LLM powered, then just optimize its "computational graph" (we
> calculate for each song a metric of compatibility to blend with each other,
> don't we? if not, then i'm mistaken, and ignore) and create the mix without
> LLM. But at this point, allow for user to either for Claude, authorize with
> OAuth (on the browser?) with Claude, or likewise codex, or likewise Grok. Also
> for each of these 3, Claude, Grok, and OpenAI's GPT codex, be able to provide
> a .env that'll have the API keys (or the best way to do that to have this
> local application keep the API keys). OR, finally, use llama-cpp's
> llama-server, and call that for help. Keep Candidate playback order list, that
> looks nice. But yeah we gotta refactor from the step Build mix plan. Shuffle
> opener doesn't help much either in creating, a one shot or best first try mix.
> that also follows our user stories too. Help!
> ```
>
> ## Inferred actions
>
> - **Constraint (preserve):** Curate page plan picker (open / New / Duplicate),
>   New-music scan summary + Check for new music, collection chooser (Known
>   collections, Use selected, Start new collection…), search + add from Library
>   into Enabled set, Archive first toggle + Clear set, built-in audio preview,
>   Finalize for Mixxx; Create-the-mix Analyze & enrich missing with a per-file
>   log, Candidate playback order list.
> - **Correct:** Analyze & enrich must not depend on per-song file permission
>   prompts; access is granted per volume (recursively). Supersedes the
>   "macOS may still prompt per track" acceptance note in
>   `story__when_i_finalize_a_set_i_enrich_build_a_mix_plan_and_start_mixxx.md`.
> - **Correct:** Build mix plan ordering must not echo selection order; it must
>   optimize blend quality over the whole set, with backbeat (snare) matching as
>   a hard rule in every profile, including DJ showcase and Mix to listen.
> - **Remove:** NemoClaw and H Company as Build-mix-plan order engines; Shuffle
>   opener.
> - **Add:** model providers for Build mix plan — Claude, OpenAI Codex/GPT, Grok
>   (each by browser sign-in or by locally stored API key) and a local
>   llama.cpp `llama-server`; with no provider, a deterministic graph optimizer
>   builds the mix.
<!-- pdd-intent-entry:refactor-build-mix-plan-and-preserve-the-curate--f4cf5bf3:end -->

<!-- pdd-intent-entry:live-mini-experiments-on-a-section-of-a-mix-48d34784:start -->
## Live mini-experiments on a section of a mix

- Intent event: [`docs/intents/intent__live-mini-experiments-on-a-section-of-a-mix-48d34784.md`](intents/intent__live-mini-experiments-on-a-section-of-a-mix-48d34784.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> i like the idea of the audition and we ought to audition more experimental things in the future. currently this audition in particular doesn't sound great and might not be a good idea. In particular backbeat sync isn't there it's off by 1 beat. I'd encourage these one off auditions in the future for things we want to experiment with. Becaue now we found out if an idea is good or not! (this specific time it might not be). So how about this, I want to try, so this won't modify the full mix with all the songs, and htis should be a user story because I've been thinkign about it a long time, while working with a LLM whether in claude code, codex, grok build, hermes agent, etc., we want to be able to "test" and "experiment" on smaller sections of a mix, whether it's a transition, or cueing a part of a song to repeat and loop over and over, or to create a new blend and new sound, whether 2 or 3 or more decks, without having for the user to listen and sit through entire mix and reconstructing netire mix. Our claw-dj "harness" should allow for this "mini" expeirmentation, work and iterative with the LLM or AI agent, AI harness on smaller parts of the mix which if successful will be incorporated into the larger mix with all the songs.
>
> Earlier in the same conversation: let's not rely on ffmpeg at all; we want to mix live. no rendered WAV. use mixxx or tools, functions using mixxx and mix live.
<!-- pdd-intent-entry:live-mini-experiments-on-a-section-of-a-mix-48d34784:end -->

<!-- pdd-intent-entry:loop-one-bar-live-then-blend-or-drop-into-the-ne-4cbf3ed6:start -->
## Loop one bar live, then blend or drop into the next song

- Intent event: [`docs/intents/intent__loop-one-bar-live-then-blend-or-drop-into-the-ne-4cbf3ed6.md`](intents/intent__loop-one-bar-live-then-blend-or-drop-into-the-ne-4cbf3ed6.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> this is fire (i.e. this is great): looping one bar of Diana Ross's I'm Coming Out (grid beats 318-322, the part Mo Money Mo Problems samples) for 3 passes. As a DJ effect to then be able to take this loop repeat 2 or 3 at most 4 times (no hard upper limit but don't want to be annoying) and then mix or blend into another song or deck live would be fire (i.e. great). Is there some way to capture this in general as a technique, first described as a user story (the user the human DJ would like claw-dj to loop a single bar live, and then immediately blend into another song or drop at the right time).
<!-- pdd-intent-entry:loop-one-bar-live-then-blend-or-drop-into-the-ne-4cbf3ed6:end -->

<!-- pdd-intent-entry:skip-a-section-by-handing-off-to-the-same-song-o-4a636e8b:start -->
## Skip a section by handing off to the same song on another deck

- Intent event: [`docs/intents/intent__skip-a-section-by-handing-off-to-the-same-song-o-4a636e8b.md`](intents/intent__skip-a-section-by-handing-off-to-the-same-song-o-4a636e8b.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> this sounds great! (mix_reprise_first_full.py --start-at diddy) great job! is there a way to generalize this, or make this a user story, or amend our current user story to reflect the work you did here? this just sounds great and a lot better than the skip before. (Context, 2026-10-03: skipping Diddy's verse in Mo Money Mo Problems with an instant beat jump was audible, "you can hear the skip"; Ernest suggested instead blending the current deck into another deck playing the same song cued a little before the start of Biggie's verse. It worked once the second copy was lined up at the same point of the repeated chorus, 96 beats on, measured from the vocal, and the handoff happened late in the first chorus so most of it plays, with a 4-beat blend.)
<!-- pdd-intent-entry:skip-a-section-by-handing-off-to-the-same-song-o-4a636e8b:end -->

<!-- pdd-intent-entry:find-the-reliable-count-1-from-the-harmony-when--2ec65b5e:start -->
## Find the reliable count 1 from the harmony when the drums are too syncopated to count

- Intent event: [`docs/intents/intent__find-the-reliable-count-1-from-the-harmony-when--2ec65b5e.md`](intents/intent__find-the-reliable-count-1-from-the-harmony-when--2ec65b5e.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> As a DJ, when records are heavily syncopated or live-drummed, I want claw-dj to stop trusting drum onsets and the grid to find count 1, and instead find the reliable count 1, and the matching bar between two songs, from the harmony.
> 1. Count 1 within a song: from chroma (which notes sound, drums mostly ignored), find where the song's harmonic loop or phrase restarts and its real local tempo; use that as the bar and phrase grid for cueing and blending instead of a constant Mixxx grid that drifts on live drums.
> 2. Matching bar between songs: when two songs share harmonic material (a sample, interpolation, remix or cover), cross-correlate their chroma at several speed ratios to find which bar of one plays the same music as which bar of the other, and how much one was slowed.
> 3. Blend on it: start the incoming song exactly on that matched count 1 at the outgoing song's live tempo, one deck tuned so the shared material agrees in pitch, no quantize snap on that start, and the outgoing deck fading slowly in unison.
> 4. Human anchor: a count 1 the DJ names by ear (for example a sung word) is cross-checked against the measurement; disagreement is reported, never silently overridden.
> 5. Remembered: verified count-1 positions, matched bars, live tempos and pitch offsets are written to both songs' DJ notes so any agent harness reuses them.
> 6. Analysis only: the measurement decodes audio for numbers, never renders audio to play.
> Example: I'm Coming Out into Mo Money Mo Problems. Count-based blends kept failing; chroma showed Mo Money's 0:00 is her 2:55.6 reprise slowed from her live ~110.7 BPM to 104.4, phrase every 4 bars; starting Mo Money's count 1 on that bar in unison with a 40-count fade was verified great on 2026-10-03.
<!-- pdd-intent-entry:find-the-reliable-count-1-from-the-harmony-when--2ec65b5e:end -->

<!-- pdd-intent-entry:blend-with-gentle-faders-no-agent-moves-them-fas-b18167b2:start -->
## Blend with gentle faders: no agent moves them fast

- Intent event: [`docs/intents/intent__blend-with-gentle-faders-no-agent-moves-them-fas-b18167b2.md`](intents/intent__blend-with-gentle-faders-no-agent-moves-them-fas-b18167b2.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> As a DJ, every blend into a different song moves the faders gently, and claw-dj enforces it in code so no AI agent or harness (one-shot mix builds, hand-written live scripts, any model) can move them fast. Ernest, 2026-10-03, watching Mixxx during the Mo Money -> Ariana blend: "you're blending the channel faders moving them in which should be a gentle blend TOO FAST. I've noticed this when asking for any one shot build the mix. You and any other AI agent, AI harness has to STOP doing that. Stop moving it that fast. blend it in gently."
> 1. A blend into a different song moves each channel fader (and the crossfader) on a steady linear ramp over at least 16 counts, fading in as well as fading out; a fader never sweeps faster than full travel per 16 counts.
> 2. Exempt only when marked: beat juggling, deliberate on-beat cuts, platter/echo/filter exits, and same-song handoffs of identical material (short 4-beat blends were approved there). An exemption is explicit in the code or plan, never the default.
> 3. The plan builder never schedules a blend shorter than 16 counts, including when a quick/short brief or a per-pair override asks for less; quick briefs shorten rides and cuts, not blends.
> 4. The live runner refuses a plan with a too-short blend before anything plays, naming each offending transition.
> 5. The live toolkit refuses a too-fast channel-fader move before writing anything, and its shared moves (riff crossover, fade out) stay gentle even when their EQ part is short.
> 6. Tests fail when any of these produce a fast fader move.
<!-- pdd-intent-entry:blend-with-gentle-faders-no-agent-moves-them-fas-b18167b2:end -->

<!-- pdd-intent-entry:when-i-layer-another-record-under-a-song-one-lay-3090ed69:start -->
## When I layer another record under a song, one layer at a time, lined up by harmony

- Intent event: [`docs/intents/intent__when-i-layer-another-record-under-a-song-one-lay-3090ed69.md`](intents/intent__when-i-layer-another-record-under-a-song-one-lay-3090ed69.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> As a DJ, when I layer another record (an instrumental, a sample source) under a different song, claw-dj keeps it unmuddled and lines it up by harmony, section by section.
> 1. At most one supporting layer at a time under the song; never two instrumentals at once.
> 2. Under a section that already carries its own bass (e.g. a chorus), the layer does not add a second bass: use its riff or hook part with its bass cut, a little under full (channel fader about 0.85).
> 3. Each layered section is lined up by measured harmony (beat-synced chroma), separately: a short odd-length break in the song (Ariana Grande's 4-beat break at 1:07) shifts it against the layer's 4-bar harmony loop, so one fixed offset for the whole song is wrong after it.
> 4. Which part of the layer plays is chosen by measurement (its bass-only part, chorus bars, the bar with a sampled hook), not guessed.
> 5. Layers come in and go out on short EQ ramps over a running bed; a deck only jumps to a new section while silent. Filters are brief 1-2 beat accents, never held.
> 6. A same-beat lineage over its own instrumental may keep a continuous bed (existing full-mix layering story); a different song gets selective layers.
> Example: Mo Money Mo Problems instrumental under Ariana Grande's Break Your Heart Right Back, 2026-10-04: two instrumentals and the instrumental's bass under her second chorus were "too much" and "muddled"; one layer with the bass cut at fader 0.85 under the chorus, and per-section offsets (instrumental beat = her beat + 8 mod 16 before the break, + 4 after), were accepted.
<!-- pdd-intent-entry:when-i-layer-another-record-under-a-song-one-lay-3090ed69:end -->

<!-- pdd-intent-entry:shared-dj-brain-providers-and-streamlined-mix-bu-59a37e5d:start -->
## Shared DJ brain providers and streamlined mix builder

- Original request: [intent event](intents/intent__shared-dj-brain-providers-and-streamlined-mix-bu-59a37e5d.md).
- Scope: existing Python/JavaScript browser workflow; llama.cpp is an optional
  inference service, not a requested C++ implementation.
- Curation, mix review and note interpretation share signed-in Claude/Codex/Grok
  CLIs, API-key providers, and local llama-server. Retire NemoClaw, generic
  curation configuration and H's managed planning agent; add H's direct Models
  API using HAI_API_KEY from ignored .env and an optional model override.
- Keep .env.example versionable and secrets out of Git, browser payloads and plans.
- Create the mix uses one model selector, clear feel choices, a multiline brief
  and one primary Build action. Experimental transition formats and previewed
  note edits remain available under Advanced. Picks and notes are reviewed;
  Start mix stays a separate explicit action.
- Preserve effective DJ notes, exclusions, phrase/verse safety, stem layering,
  tempo/key compatibility, backbeat labels, gentle fades, guarded optimization
  and authored-performance protection. Missing BPM requires analysis before Build.
- Follow-up advice: first consider same-song skip/re-entry handoffs and measured
  short-intro extension; sample/source unison needs measured alignment; sustained
  third-deck support needs validated allocation and monitoring. These are future
  implementation candidates, not new automatic features in this refactor.

Acceptance: [shared workflow story](../user_stories/story__shared_dj_brain_providers_and_simple_mix_build.md).
Research: [H Company API](H_COMPANY_MODELS_API.md).
<!-- pdd-intent-entry:shared-dj-brain-providers-and-streamlined-mix-bu-59a37e5d:end -->

<!-- pdd-intent-entry:evidence-gated-advanced-techniques-in-the-generi-7ab3a6e9:start -->
## Evidence-gated advanced techniques in the generic mix builder

- Intent event: [`docs/intents/intent__evidence-gated-advanced-techniques-in-the-generi-7ab3a6e9.md`](intents/intent__evidence-gated-advanced-techniques-in-the-generi-7ab3a6e9.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `python`

> git tag and push to origin the master branch, then your branch currently, after you've git committed the relevant files: "ernestyeung@Ernests-Mac-mini claw-dj % git status
> On branch feat/shared-dj-brain-providers
> Changes not staged for commit:
>   (use "git add/rm <file>..." to update what will be committed)
>   (use "git restore <file>..." to discard changes in working directory)
> 	modified:   .env.example
> 	modified:   .pddrc
> 	modified:   PROGRESS.md
> 	modified:   architecture.json
> 	modified:   brain/llm_providers.py
> 	modified:   brain/mix_directives.py
> 	modified:   brain/pick_candidates.py
> 	modified:   brain/playlist_editor.py
> 	modified:   brain/web/playlist.html
> 	modified:   docs/HANDOFF.md
> 	modified:   docs/PRODUCT_INTENT.md
> 	modified:   prompts/brain/llm_providers_Python.prompt
> 	modified:   prompts/brain/plan_mix_build_Python.prompt
> 	modified:   tests/test_llm_providers.py
> 	modified:   tests/test_mix_order_brief.py
> 	deleted:    tests/test_nemoclaw_sandbox_resolve.py
>
> Untracked files:
>   (use "git add <file>..." to include in what will be committed)
> 	docs/H_COMPANY_MODELS_API.md
> 	docs/LISTENING_LOG_50_CENT_G_UNIT_TRIBUTE_VOL_1_2026-09-05.md
> 	docs/OVERLAP_PARITY_REVIEW_2026-09-05.md
> 	docs/PLAN_REPRODUCIBILITY_50_CENT_G_UNIT_TRIBUTE_VOL_1_2026-09-05.md
> 	docs/WHO_SHOT_YA_LISTENING_REVIEW_2026-09-05.md
> 	docs/intents/intent__shared-dj-brain-providers-and-streamlined-mix-bu-59a37e5d.md
> 	docs/intents/request__jadakiss_who_shot_ya_next_to_k_dot.md
> 	docs/intents/request__jealous_backbeat_parity.md
> 	docs/intents/request__stunt_101_backbeat_repair.md
> 	prompts/brain/dj_brain_workflow_Python.prompt
> 	tests/browser/
> 	tests/run_dj_workflow_checks.py
> 	tests/test_dj_brain_providers.py
> 	user_stories/story__shared_dj_brain_providers_and_simple_mix_build.md
>
> no changes added to commit (use "git add" and/or "git commit -a")
> ernestyeung@Ernests-Mac-mini claw-dj % " , tag that and then like do the change to generic builder in the stages you mentioned, do those changes where we're adding those advanced techniques with those musical safeguards into the generic builder, and once those are git committed, tag that too. Also, for .env.example or in general, can you get me the latest model name I should be using for H compnay, because it's a tedious step to get the right model name and latest one, so this is good in .env.example so far, just double check it's the latest and greatest: CLAWDJ_HCOMPANY_MODEL=holo3-1-35b-a3b
<!-- pdd-intent-entry:evidence-gated-advanced-techniques-in-the-generi-7ab3a6e9:end -->

<!-- pdd-intent-entry:one-shot-mixes-and-agent-refinement-of-the-curre-3dc013eb:start -->
## One-shot mixes and agent refinement of the current plan

- Intent event: [`docs/intents/intent__one-shot-mixes-and-agent-refinement-of-the-curre-3dc013eb.md`](intents/intent__one-shot-mixes-and-agent-refinement-of-the-curre-3dc013eb.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> ok go ahead and do those recommended user stories, and take any other actions
<!-- pdd-intent-entry:one-shot-mixes-and-agent-refinement-of-the-curre-3dc013eb:end -->

<!-- pdd-intent-entry:can-you-make-it-so-the-button-build-mix-plans-al-5c9db8d4:start -->
## Can you make it so the button Build mix plans allow for more turns?

- Intent event: [`docs/intents/intent__can-you-make-it-so-the-button-build-mix-plans-al-5c9db8d4.md`](intents/intent__can-you-make-it-so-the-button-build-mix-plans-al-5c9db8d4.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> Can you make it so the button Build mix plans allow for more turns?
<!-- pdd-intent-entry:can-you-make-it-so-the-button-build-mix-plans-al-5c9db8d4:end -->

<!-- pdd-intent-entry:harness-neutral-local-obs-control-for-claw-dj-a8742751:start -->
## Harness-neutral local OBS control for claw-dj

- Intent event: [`docs/intents/intent__harness-neutral-local-obs-control-for-claw-dj-a8742751.md`](intents/intent__harness-neutral-local-obs-control-for-claw-dj-a8742751.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `python` (approved library + JSON CLI; supersedes intake's Rust inference)

> I've just installed OBS and from OBS I was able to sign into Twitch and auithorize OBS to make changes. Could you figure out how to use my OBS once I've opened it up, and create a MCP or if MCP is overkill, enough tools and PYthong or Rust functions and code to make local OBS usable by you hermes-agent or any other AI agent, AI harness?

Accepted interpretation: [OBS_CONTROL_APPROVAL.md](intents/OBS_CONTROL_APPROVAL.md).
Separate localhost OBS WebSocket client and JSON CLI, explicit write/output
permission declarations, no Twitch credential access or mixing-engine changes.
MCP is deferred. Live read-only authentication is separate from synthetic proof.
Usage: [OBS_AGENT_CONTROL.md](OBS_AGENT_CONTROL.md).
<!-- pdd-intent-entry:harness-neutral-local-obs-control-for-claw-dj-a8742751:end -->

<!-- pdd-intent-entry:pop-up-music-facts-and-ernest-s-commentary-over--71fbe377:start -->
## Pop-up music facts and Ernest's commentary over the stream and videos

- Intent event: [`docs/intents/intent__pop-up-music-facts-and-ernest-s-commentary-over--71fbe377.md`](intents/intent__pop-up-music-facts-and-ernest-s-commentary-over--71fbe377.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> I'm streaming on Twitch (https://www.twitch.tv/clawdj) with claw-dj running autonomously on the Mac mini on this network. I want an application that periodically shows, in large text, interesting music facts about the songs and artists we're playing, much like VH1's Pop-Up Video pop-ups while music videos played. I also want to write at length about my thoughts on music, pop culture, the development and progression of hip hop and R&B, and my opinions about hip hop and R&B; the application then pops up snippets of that, or a progression of text from my commentary, either quoting me directly or a distillation of my thoughts. It belongs inside claw-dj as its own mini-application. It runs while the music plays on stream, and can also be used when creating short-form content or long-form full-mix videos. When I'm the one saying something (a direct quote or a distillation of my thoughts), mark it with EY, my initials, or a very small, subtle asterisk or EY icon; otherwise the music facts the agent surfaces are the agent's own and carry no EY mark. My writing is public, so it lives in the repo in a subdirectory named for me, so other people can add their own commentary under their own names in the future.
<!-- pdd-intent-entry:pop-up-music-facts-and-ernest-s-commentary-over--71fbe377:end -->

<!-- pdd-intent-entry:native-obs-pop-ups-with-automatic-and-manual-mod-40842147:start -->
## Native OBS pop-ups with automatic and manual modes

- Intent event: [`docs/intents/intent__native-obs-pop-ups-with-automatic-and-manual-mod-40842147.md`](intents/intent__native-obs-pop-ups-with-automatic-and-manual-mod-40842147.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> Build the native OBS version of the pop-ups for the lowest memory footprint on the stream machine: drive OBS's own text sources through the existing authenticated OBS control instead of a browser source, sized to my actual (smaller than 1920x1080) canvas because I want to spend less bandwidth on video and more on audio. Give it an automatic mode for unattended streams and a manual mode where I can flip forward, go back, show, hide, pause and resume cards. Let me preview the text without OBS.
<!-- pdd-intent-entry:native-obs-pop-ups-with-automatic-and-manual-mod-40842147:end -->

<!-- pdd-intent-entry:pitch-play-original-user-request-2026-10-15-49f842d4:start -->
## Pitch play — original user request (2026-10-15)

- Intent event: [`docs/intents/intent__pitch-play-original-user-request-2026-10-15-49f842d4.md`](intents/intent__pitch-play-original-user-request-2026-10-15-49f842d4.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `rust`

> # Pitch play — original user request (2026-10-15)
>
> The same request was sent twice; preserve it once. This is intent input, not an approved implementation contract.
>
> Working in this repo: /Users/ernestyeung/.openclaw/workspace/repos/claw-dj
>  and take note of this tik tok: https://www.tiktok.com/@numark_dj/video/7671346273600998686?is_from_webapp=1&sender_device=pc i.e. https://www.tiktok.com/@numark_dj/video/7671346273600998686?is_from_webapp=1&sender_device=pc here: /Users/ernestyeung/Downloads
>  i already downloaded as -rw-r--r--@  1 ernestyeung  staff   10059378 Oct 15 22:04 Download.mp4
>  can you appropriately rename it, here's some "metadata" that might be useful : "/Users/ernestyeung/.openclaw/workspace/Data/Public/Images tiktokNumarkQuickBitOfPitchPlay.jpg just parse that image file for the text caption (tik tok is weird it doesn't let me cmd-c and copy on MAc Mini the text of a video), ok take this video, rename it so it's not generate Download.mp4 (keep it mp4 format of course) then move it to somewhere appropriate,y maybe like /Users/ernestyeung/.openclaw/workspace/Data/Public/Videos/TikTok
>  and parse out the audio, the video (screenshots at appropriate places could be effective to help you and other AI agents understand and grasp this video), (there's really no spoken vocals or speech to text). And analyze what the DJ is doing with "pitch play". So this could be part of a user story, or an epic, if you will, because this will be a capability for claw-dj that we'll work on and iterate as we gain more knowledge, skill, and sophistication, and trial and error: we want to be able to create in our mix the "pitch play" that results in the pitch play in this video and any other examples we surface. Because we are software based and software defined, and have mixxx and can modify mixxx and build our own binary as we want (we've already done it opening up the ports), we want to be able to do pitch play in mixxx. Let's iterative build this up, with good testing, and starting simple to something like shown in this video and any other examples we surface. So we already know more or less how to repeat a cue, in fact we have a user story for repeating for instance 4 bars (but it sounded like he repeated 8 bars or something?), and then he repeated that arpeggio (downward arpeggio) multiple times, and then somehow cued different pitches of Alicia Key's You Don't Know My Name, so that he could play the main "melody" (characteristic melody?) of Upgrade U by Beyonce. So ccheck if mixxx has this ability (I don't see any pitch buttons like on that controller tbh?) or if we need to implement it outside in Rust of mixxx or modify mixxx itself (and of course rebuild mixxx). Don't be afraid to go online to do deep research and use rea skill if necessary to see how other controllers work that do this "pitch play" (what is stems control?) , oh also, as a general note; that vocal DJ tag at least to me is annoying, and we don't have to implement that at all and just ignore that DJ tag DJ shoutout, DJ signature vocally, out of the parsing and any parsing in the future.
<!-- pdd-intent-entry:pitch-play-original-user-request-2026-10-15-49f842d4:end -->

<!-- pdd-intent-entry:no-abrupt-cut-offs-echo-cut-and-brake-exits-only-22291d42:start -->
## No abrupt cut-offs: echo, cut and brake exits only when Ernest asks

- Intent event: [`docs/intents/intent__no-abrupt-cut-offs-echo-cut-and-brake-exits-only-22291d42.md`](intents/intent__no-abrupt-cut-offs-echo-cut-and-brake-exits-only-22291d42.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> Ernest, 2026-10-17, after auditioning an agent's 4-beat echo-out "fix" for Sade - Turn My Back -> Justin Bieber - Sorry in rnb-cooldown-mix-vol-02: "202 is terrible. I hate the sharp cut off of Sade's song. DO NOT DO THAT. Does it warrant a user story or do we have a user story that we do not do abrupt cut offs like that except very rarely and with a lot of care when we want to highlight a drop or do some interesting pitch play work? DO NOT DO THAT AGAIN Icannot emphasize. Please." Then: "go ahead with those user story amends".
> Amend the gentle-faders story (it listed platter/echo/filter exits and deliberate on-beat cuts as allowed exemptions, and Build could pick an echo-out or a hard cut by itself):
> 1. A song never ends with an abrupt cut-off: no echo-out exit, hard or on-beat cut, half-time-or-cut, brake, spinback or filter-drop exit.
> 2. Such an exit is allowed only very rarely, when Ernest deliberately asks for one to highlight a drop or for pitch-play work, recorded in the plan with his reason.
> 3. An abrupt exit is never the fix for a pair that does not blend (tempo gap, syncopation, grid drift). Re-pair or reorder instead so a gentle blend of at least 16 counts works.
> 4. The plan builder never chooses one by itself: not from a model's review, not for a large tempo gap.
> 5. The live runner refuses a plan containing an abrupt exit that is not marked as Ernest's deliberate request, naming each transition, before anything plays.
> Beat juggling and same-song handoffs of identical material keep their existing exemptions.
<!-- pdd-intent-entry:no-abrupt-cut-offs-echo-cut-and-brake-exits-only-22291d42:end -->

<!-- pdd-intent-entry:users-ernestyeung-openclaw-workspace-data-public-e6818f63:start -->
## /Users/ernestyeung/.openclaw/workspace/Data/Public/Videos/TikTok for...

- Intent event: [`docs/intents/intent__users-ernestyeung-openclaw-workspace-data-public-e6818f63.md`](intents/intent__users-ernestyeung-openclaw-workspace-data-public-e6818f63.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `python, rust`

> /Users/ernestyeung/.openclaw/workspace/Data/Public/Videos/TikTok for this file in there: Download.mp4 help me rename it into an appropriate filename, I got the video from here: https://www.tiktok.com/@djphilharris/video/7697287199431216406?is_from_webapp=1&sender_device=pc&web_id=7691175570239751694 then, for claw-dj repo, here /Users/ernestyeung/.openclaw/workspace/repos/claw-dj parse this video for audio transcript and screenshots and take a "cluster" around when he actually shows you in the video how to do a DJ technique on the deck. And then after parsing, implement Rust and if necessary Python functions to do these techniques on mixxx please with claw-dj please.
>
> and while these are techniques for electronic music, we could try it for hip-hop and rnb. and these techniques are subject or the Rust/PYthon AI tools in claw-dj are subject to our iterative testing please. there should be 3 techniques
>
> or "combos"
<!-- pdd-intent-entry:users-ernestyeung-openclaw-workspace-data-public-e6818f63:end -->

<!-- pdd-intent-entry:choose-transitions-by-model-or-by-hand-with-a-tr-a5b9978e:start -->
## Choose transitions by model or by hand, with a Transitions page

- Intent event: [`docs/intents/intent__choose-transitions-by-model-or-by-hand-with-a-tr-a5b9978e.md`](intents/intent__choose-transitions-by-model-or-by-hand-with-a-tr-a5b9978e.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> should we just rely on the LLM to choose which of these transitions to apply and also allow the user to specify them for the choice of type of transition? LEt's do both and for the latter, should we have in GUI have a page to remind the user of these "options" for transitions?
<!-- pdd-intent-entry:choose-transitions-by-model-or-by-hand-with-a-tr-a5b9978e:end -->

<!-- pdd-intent-entry:build-review-turns-request-is-settled-c3cd44cf:start -->
## Build review turns request is settled

- Intent event: [`docs/intents/intent__build-review-turns-request-is-settled-c3cd44cf.md`](intents/intent__build-review-turns-request-is-settled-c3cd44cf.md)
- Change kind: `replace`
- Supersedes: `can-you-make-it-so-the-button-build-mix-plans-al-5c9db8d4`
- Scope: `existing_pdd_change`
- Technology: `not stated`

> The October request "Can you make it so the button Build mix plans allow for more turns?" is finished as far as I am concerned. "More turns" meant model turns in the Build review, and the one-answer review settled it. Nothing more is wanted there.
<!-- pdd-intent-entry:build-review-turns-request-is-settled-c3cd44cf:end -->

<!-- pdd-intent-entry:stems-layer-vocal-level-play-out-ending-no-slowd-6ddfa573:start -->
## Stems layer: vocal level, play-out ending, no slowdown after the vocal

- Intent event: [`docs/intents/intent__stems-layer-vocal-level-play-out-ending-no-slowd-6ddfa573.md`](intents/intent__stems-layer-vocal-level-play-out-ending-no-slowd-6ddfa573.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> On the Stems page, when I play a vocals-only track over an instrumental live in Mixxx, finish three things. First, let me set how loud the vocal is against the instrumental, in dB, for that play: left blank it uses the level the planner works out today, and the page remembers the last number I used. Example: the UGK and OutKast Int'l Players Anthem a cappella over Wham!'s Careless Whisper instrumental sounded right to me with the vocal 4 dB under the instrumental for the whole song and 7 dB under for a short excerpt; the planner's own level, about 2 dB over, was too loud. Second, give me a choice of ending: fade the instrumental after the vocal's last word as today, or let the instrumental keep playing at the same level and tempo to the end of its own recording with no fade, so the result stands as its own remix. Third, fix the slowdown at the end: when the vocal track runs out before the layer ends, the instrumental is dragged about 3 percent slow because it is still being steered at a stopped vocal deck (I measured 77.9 down to 74.4 BPM). From the vocal's last word the instrumental must hold the tempo it had been running, and the "held the snares within" figure must count only the time the vocal was sounding. The dry-run plan must say which level and which ending it will use. Nothing is rendered; it stays live in Mixxx.
<!-- pdd-intent-entry:stems-layer-vocal-level-play-out-ending-no-slowd-6ddfa573:end -->

<!-- pdd-intent-entry:stems-page-analyze-the-picked-vocal-and-instrume-aed9e928:start -->
## Stems page: analyze the picked vocal and instrumental

- Intent event: [`docs/intents/intent__stems-page-analyze-the-picked-vocal-and-instrume-aed9e928.md`](intents/intent__stems-page-analyze-the-picked-vocal-and-instrume-aed9e928.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> On the Stems page I picked a vocal and an instrumental that were never analyzed and Play together in Mixxx failed with "the vocal's tempo is unknown: no full mix of the same song lines up with it and there is no BPM for the acapella; pass --vocal-bpm". Example: Back To Life (A Cappella Intro Version) over 50 Cent's Outta Control instrumental; none of the Back To Life versions in my library has a BPM. We need to be able to do the metadata population thing on the Stems page just like the Analyze and enrich missing button on the Curate and Create the mix pages: one Analyze button for the vocal and instrumental I picked that also covers the full mixes of the vocal's song, gets BPM and key through Mixxx on its muted analysis deck, then fills the same lyrics, chroma, phrases and beat timing, shows progress lines while it runs, and refreshes the two lists when it finishes so the BPM and key show. When a plan or a play fails because a tempo or analysis is missing, the page says so in plain words and points at the Analyze button instead of naming a command-line flag. It never starts playback, and nothing is rendered.
<!-- pdd-intent-entry:stems-page-analyze-the-picked-vocal-and-instrume-aed9e928:end -->

<!-- pdd-intent-entry:stems-layer-choose-whose-tempo-to-match-or-a-com-70ebcbb8:start -->
## Stems layer: choose whose tempo to match, or a compromise

- Intent event: [`docs/intents/intent__stems-layer-choose-whose-tempo-to-match-or-a-com-70ebcbb8.md`](intents/intent__stems-layer-choose-whose-tempo-to-match-or-a-com-70ebcbb8.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> On the Stems page, once a pair is picked, as a user I want the option to analyze it. And then if the tempo is too far away that's ok: as a user give me the option on the GUI to choose either match the tempo of the vocals-only track, or match the tempo of the instrumental, or "compromise" (find a middle tempo to play each at). Example: Back To Life (A Cappella Intro Version) at 100.9 BPM over 50 Cent's Outta Control instrumental at 93.0 BPM was refused with "tempos too far apart for a clean layer: vocal 100.9 vs instrumental 93.0 BPM (+8.6%); pick a closer bed". With match vocals the instrumental plays at 100.9; with match instrumental the vocal plays at 93.0; with compromise both play at about 96.9. Matching the vocal's tempo stays the default, as today. The dry-run plan says which tempo each track will play at and by how many percent each is moved, and warns in plain words when a track is moved more than 8 percent, instead of refusing. Keylock stays on so the pitch does not change, the snares still line up, and nothing is rendered.
<!-- pdd-intent-entry:stems-layer-choose-whose-tempo-to-match-or-a-com-70ebcbb8:end -->

<!-- pdd-intent-entry:stems-separate-any-full-song-into-stems-and-laye-13971a6b:start -->
## Stems: separate any full song into stems and layer them live

- Intent event: [`docs/intents/intent__stems-separate-any-full-song-into-stems-and-laye-13971a6b.md`](intents/intent__stems-separate-any-full-song-into-stems-and-laye-13971a6b.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `not stated`

> Ernest, 2026-11-29, verbatim: "does mixxx and claw-dj have the ability to do live stem separation? As a user of mixxx, our fork of mixxx specifically, and claw-dj, I'd like to be able to do live stem separation, or at least have a mix plan that can do so. If this is feasible let's do it, modify the mixxx code if necessary. Also, I *really* really like how the mix of Careless Whisper and vocals of UGK and Andre 3000 went."
>
> This supersedes the 2026-10-31 instruction "Propose it, don't build it yet" for docs/proposals/STEM_SEPARATION_DEMUCS.md.
>
> Measured on his Mac on 2026-11-29 (facts, not wishes):
> - The installed Mixxx fork already plays Native Instruments stem files (.stem.mp4): a deck that loads one reports stem_count 4 and exposes [ChannelN_Stem1..4] volume and mute through the control API. Stem order is drums, bass, other, vocals. No Mixxx source change is needed.
> - Mixxx only recognises the file as stems when it carries the moov/udta/stem manifest atom; five stereo streams alone load as an ordinary track.
> - Demucs (htdemucs, MIT) separates a 5-minute song in about 60 seconds on the CPU, and the four stems add back up to the original within about -42 dB. The Apple GPU (PyTorch MPS) path is 3-4x faster but returns wrong audio (stems do not add up), so it must not be used.
> - Mixxx has no real-time separation and Demucs cannot run sample-by-sample, so separation happens ahead of the moment the stems are needed, never inside the audio engine.
>
> What the operator wants:
> 1. On the Stems page, find any full song in the library and make stems for it ("Make stems"). This runs in the background, one song at a time, shows progress, and is refused while a live mix, a live layer or an analysis is running in Mixxx-critical ways only if it would disturb them (separation itself does not touch Mixxx).
> 2. A song with stems appears in both Stems lists: its separated vocal among the vocals and its separated instrumental among the instrumentals, each labelled "separated" so a studio acapella or instrumental stays distinguishable.
> 3. Picking a separated vocal and/or a separated instrumental plans and plays exactly like any other pair (vocal level, ending, tempo mode, count shift all apply). The layer loads the stem file on the deck and mutes the stems that are not wanted: drums, bass and other for a vocal; vocals for an instrumental. The stem mutes are put back afterwards.
> 4. Timing comes from the full song itself: a separated stem is sample-aligned with its source, so the source's measured beat map and snare apply with offset 0 and the backbeat is measured, not guessed.
> 5. Levels: a separated vocal is quieter than its whole song and a separated instrumental slightly quieter; the plan accounts for that from the measured loudness of the parts, and the operator's explicit vocal level still wins.
> 6. Choosing a full song that has no stems yet as a vocal gives a plain message that it needs stems first and names the page action, never a command-line flag.
>
> Rules:
> - The separated file is a cache of source material, not a demo, a mix or a recording. It is written outside the music library folders and outside the repository (default ~/Music/claw-dj/stems, overridable by CLAWDJ_STEMS_DIR), lossless so it stays sample-aligned, with a sidecar record naming its source track, the model and the measured loudness of its parts. The original file is never modified. Nothing else is rendered: the layer still plays live in Mixxx from the stem file.
> - The separator and its heavy dependencies (PyTorch, Demucs) stay out of the base install: the separation worker runs in its own uv-managed environment as a child process.
> - If the source file changes (size or modified time), its old stems no longer count.
> - No saved mix plan and no planner behaviour for full mixes changes in this step. Using stems inside a full set's transitions (for example dropping the outgoing vocal during a blend) is a later step that waits for his listening verdict on separated layers.
<!-- pdd-intent-entry:stems-separate-any-full-song-into-stems-and-laye-13971a6b:end -->

<!-- pdd-intent-entry:stems-save-a-remix-and-replay-it-65f1e7ba:start -->
## Stems: save a remix and replay it

- Intent event: [`docs/intents/intent__stems-save-a-remix-and-replay-it-65f1e7ba.md`](intents/intent__stems-save-a-remix-and-replay-it-65f1e7ba.md)
- Change kind: `add`
- Supersedes: none
- Scope: `existing_pdd_change`
- Technology: `python`

> Ernest, 2026-11-29, verbatim, about the vocal-over-instrumental layer he had just played from the Stems page (Raekwon "Criminology (Acappella)" over Jay-Z "99 Problems (The Prodigy Remix - Instrumental)", tempo matching the instrumental, fade after the vocal, level left to the planner): "For the current "remix" I have on http://127.0.0.1:8787/#stems how do I "save" it? As a user if I like something I'd like to save it. no need to record the live right now, just the .json or whatever needed for mixxx to replay it, with the options i chose."
>
> Facts today:
> - The Stems page can plan and play a pair but keeps nothing: after a reload the picks and options are gone.
> - `python -m hands.stem_layer --save-plan FILE` already writes the full layer plan JSON (both tracks, cues, both beat maps, tempo, levels, ending), but nothing can play a saved plan back, and the page has no way to ask for it.
> - The page's layer session remembers the vocal, the instrumental and the options of the last plan or play.
>
> What the operator wants:
> 1. A "Save this remix" action on the Stems page for the pair and options that were last planned or played there. It saves exactly that: the vocal, the instrumental, the vocal start, the bars of instrumental alone, the count shift, the ending, the tempo mode, the vocal level as it was resolved (a calculated level is saved as the number that was heard, so a replay sounds the same), and the full layer plan, so Mixxx replays the same performance without measuring again.
> 2. Each saved remix has a name. The default is "<vocal title> over <instrumental title>"; he can type another. Saving never overwrites another saved remix: a name already in use gets a number added.
> 3. A "Saved remixes" list on the Stems page, newest first, each with: Play (live in Mixxx, through the same explicit "Play in Mixxx now" tick as any layer), Plan (dry run), Load (puts its vocal, instrumental and options back into the form so he can change something and save again), and Remove (asks first; removes only the saved file).
> 4. Replay uses the saved plan as it stands. If a track's file is gone, or a separated part's stems are missing or stale, replay is refused with a plain message before Mixxx is touched.
> 5. The same from the command line: play or dry-run a saved remix file.
>
> Rules:
> - A saved remix is a small JSON file of decisions and timings, never audio. Saving does not record, render, start playback or touch Mixxx.
> - Saved remixes live with the other human decisions in the gitignored data folder (brain/data/remixes), one file per remix, readable by hand. They are his work and cannot be rebuilt by scanning, so nothing deletes or rewrites one except his own Remove or a save of that same remix.
> - Saving is only possible for a plan that succeeded (a dry run or a play that did not fail); a failed or refused plan cannot be saved.
> - No saved mix plan and no full-set planner behaviour changes.
<!-- pdd-intent-entry:stems-save-a-remix-and-replay-it-65f1e7ba:end -->
