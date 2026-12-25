//! Opt-in two-source combo1 handoff. Python owns sources, identities and restoration.
use crate::{
    fx_combos::Event,
    pitch_play::{Clock, Controls},
};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

/// The beat lock fires this long after the incoming starts, while its gain is
/// still about 1% of full travel, and is released again after the pulse.
const PHASE_LOCK_DELAY: f64 = 0.1;
const PHASE_LOCK_PULSE: f64 = 0.05;
/// The tempo match comes first, so the phase is aligned at the matched tempo.
const TEMPO_LOCK_DELAY: f64 = 0.05;
/// Mixxx's order of the parts of a stem file: drums, bass, other, vocals.
const STEM_LANES: u8 = 4;
const VOICE_LANE: u8 = 4;

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Score {
    /// Channel-fader exit mode: separate beds by default; explicit lead allows overlap.
    #[serde(default)]
    pub entry_after_fade: bool,
    #[serde(default)]
    pub incoming_lead_beats: f64,
    #[serde(default)]
    pub incoming_fade_beats: Option<f64>,
    #[serde(default)]
    pub crossfade_start_beats: f64,
    #[serde(default)]
    pub crossfade_beats: Option<f64>,
    /// Beats the outgoing stays at full gain after the anchor before its fade
    /// begins, so the incoming can enter earlier than the fade itself.
    #[serde(default)]
    pub outgoing_hold_beats: f64,
    /// One beat-phase alignment of the incoming to the outgoing just after it
    /// starts, while its gain is still about zero. Overlapped entries only.
    #[serde(default)]
    pub phase_lock: bool,
    /// One tempo match of the incoming to the outgoing just before the phase
    /// alignment, so the two do not drift apart during the overlap. The parent
    /// puts the incoming back at its own tempo when the handoff is over.
    #[serde(default)]
    pub tempo_lock: bool,
    pub from_deck: u8,
    pub to_deck: u8,
    pub bpm: f64,
    pub beats: f64,
    /// Beats after the outgoing fade begins at which the Echo and the filter
    /// switch on. Negative: during the hold, while the outgoing is still at
    /// full gain, so the Echo is fed a full-level deck. Never before the anchor.
    pub effect_start_beat: f64,
    pub filter_rise_beats: f64,
    /// Voice carry-over. The outgoing deck plays a stem file; its drums, bass and
    /// music leave from this beat (counted like `effect_start_beat`) over
    /// `band_out_beats`, and its voice stays for the deck's own fade and Echo.
    /// Both or neither.
    #[serde(default)]
    pub band_out_start_beat: Option<f64>,
    #[serde(default)]
    pub band_out_beats: Option<f64>,
    pub tail_beats: f64,
    pub wet: f64,
    pub feedback: f64,
    pub echo_beats: f64,
    pub filter_peak: f64,
    pub max_late_seconds: f64,
    pub unit: u8,
    pub slot: u8,
    pub out_duration: f64,
    pub in_duration: f64,
    pub out_sr: f64,
    pub in_sr: f64,
    pub out_loop_end: f64,
    pub in_loop_end: f64,
    pub in_cue: f64,
}
impl Score {
    fn out(&self) -> String {
        format!("[Channel{}]", self.from_deck)
    }
    fn inc(&self) -> String {
        format!("[Channel{}]", self.to_deck)
    }
    fn unit(&self) -> String {
        format!("[EffectRack1_EffectUnit{}]", self.unit)
    }
    fn slot(&self) -> String {
        format!("[EffectRack1_EffectUnit{}_Effect{}]", self.unit, self.slot)
    }
    fn filter(&self) -> String {
        format!("[QuickEffectRack1_{}]", self.out())
    }
    fn stem(&self, lane: u8) -> String {
        format!("[Channel{}_Stem{lane}]", self.from_deck)
    }
    fn side(deck: u8) -> f64 {
        if deck == 1 { -1. } else { 1. }
    }
    pub fn seconds(&self) -> f64 {
        if self.entry_after_fade {
            (self.outgoing_hold_beats
                + (self.beats + self.tail_beats)
                    .max(
                        self.beats - self.incoming_lead_beats
                            + self.incoming_fade_beats.unwrap_or(self.beats),
                    )
                    .max(
                        self.crossfade_beats
                            .map_or(0., |n| self.crossfade_start_beats + n),
                    ))
                * 60.
                / self.bpm
        } else {
            (self.beats + self.tail_beats) * 60. / self.bpm
        }
    }
    pub fn compile(&self) -> Result<Vec<Event>> {
        ensure!(
            (1..=2).contains(&self.from_deck)
                && (1..=2).contains(&self.to_deck)
                && self.from_deck != self.to_deck,
            "distinct decks1/2 required"
        );
        ensure!(
            (1..=4).contains(&self.unit) && (1..=3).contains(&self.slot),
            "invalid FX reservation"
        );
        for (v, lo, hi, name) in [
            (self.bpm, 40., 200., "bpm"),
            (self.beats, 16., 64., "beats"),
            (self.incoming_lead_beats, 0., 48., "incoming lead"),
            (self.outgoing_hold_beats, 0., 32., "outgoing hold"),
            (self.crossfade_start_beats, 0., 64., "crossfade start"),
            (
                self.incoming_fade_beats.unwrap_or(self.beats),
                16.,
                64.,
                "incoming fade",
            ),
            (self.effect_start_beat, -32., 64., "effect start"),
            (self.filter_rise_beats, 1., 64., "rise"),
            (self.tail_beats, 1., 4., "tail"),
            (self.wet, 0., 0.75, "wet"),
            (self.feedback, 0., 0.65, "feedback"),
            (self.filter_peak, 0.5, 0.85, "filter"),
            (self.max_late_seconds, 0.005, 0.05, "deadline"),
            (self.out_sr, 8000., 192000., "out sr"),
            (self.in_sr, 8000., 192000., "in sr"),
            (self.out_duration, 1., 86400., "out duration"),
            (self.in_duration, 1., 86400., "in duration"),
            (self.in_cue, 0., 86400., "cue"),
        ] {
            ensure!(v.is_finite() && v >= lo && v <= hi, "invalid {name}");
        }
        if let Some(n) = self.crossfade_beats {
            ensure!(
                n.is_finite() && (16. ..=64.).contains(&n),
                "invalid crossfade duration"
            );
            ensure!(
                self.crossfade_start_beats <= self.beats,
                "crossfade starts after outgoing fade"
            );
        } else {
            ensure!(
                self.crossfade_start_beats == 0.,
                "crossfade start requires duration"
            );
        }
        ensure!(
            self.entry_after_fade
                || (self.incoming_lead_beats == 0.
                    && self.incoming_fade_beats.is_none()
                    && self.crossfade_beats.is_none()
                    && self.outgoing_hold_beats == 0.
                    && !self.phase_lock
                    && !self.tempo_lock),
            "entry controls require channel-fader exit mode"
        );
        // The incoming never starts before the anchor: a longer lead needs a hold.
        ensure!(
            self.incoming_lead_beats <= self.beats + self.outgoing_hold_beats,
            "incoming lead starts before the handoff anchor"
        );
        // The effect may come on inside the hold, never before the handoff itself.
        ensure!(
            self.effect_start_beat >= -self.outgoing_hold_beats,
            "effect starts before the handoff anchor"
        );
        // The lock follows the outgoing deck, so both must be playing and audible.
        ensure!(
            !self.phase_lock || self.incoming_lead_beats >= 1.,
            "beat lock needs an overlapped entry"
        );
        ensure!(
            !self.tempo_lock || self.phase_lock,
            "tempo lock comes with the beat lock"
        );
        ensure!(
            self.band_out_start_beat.is_some() == self.band_out_beats.is_some(),
            "band exit needs a start and a length"
        );
        if let (Some(start), Some(length)) = (self.band_out_start_beat, self.band_out_beats) {
            ensure!(
                self.entry_after_fade,
                "voice carry-over requires channel-fader exit mode"
            );
            ensure!(
                start.is_finite() && length.is_finite() && (4. ..=32.).contains(&length),
                "invalid band exit"
            );
            ensure!(
                start >= -self.outgoing_hold_beats && start + length <= self.beats,
                "band exit lies outside the handoff"
            );
            // Never a hole: the next song is already playing when the drums and bass go.
            ensure!(
                start >= self.beats - self.incoming_lead_beats,
                "band leaves before the incoming starts"
            );
        }
        ensure!(
            [0.25, 0.5, 0.75, 1.].contains(&self.echo_beats),
            "invalid echo beats"
        );
        ensure!(
            self.effect_start_beat + self.filter_rise_beats <= self.beats,
            "filter rise exceeds handoff"
        );
        let margin = self.seconds() + 2. * 60. / self.bpm + self.max_late_seconds;
        ensure!(
            self.seconds() <= 200.
                && margin < self.out_duration
                && self.in_cue + margin < self.in_duration,
            "source too short"
        );
        for (end, duration, sr) in [
            (self.out_loop_end, self.out_duration, self.out_sr),
            (self.in_loop_end, self.in_duration, self.in_sr),
        ] {
            ensure!(
                end.is_finite()
                    && end > 0.
                    && end % 2. == 0.
                    && end <= duration * sr * 2.
                    && end >= duration * sr * 2. - 8.,
                "invalid native source guard"
            );
        }
        let out = self.out();
        let inc = self.inc();
        let unit = self.unit();
        let filter = self.filter();
        let duration = self.beats * 60. / self.bpm;
        let hold = self.outgoing_hold_beats * 60. / self.bpm;
        let mut events = Vec::new();
        let mut add = |seconds: f64, g: &str, k: &str, v: f64| {
            events.push(Event {
                seconds,
                group: g.into(),
                key: k.into(),
                value: v,
                ramp: false,
            })
        };
        if !self.entry_after_fade {
            add(0., &inc, "play", 1.);
            add(0., &inc, "beatsync", 1.);
        }
        let steps = (duration / 0.05).ceil() as usize;
        for i in 0..=steps {
            let p = i as f64 / steps as f64;
            let t = hold + p * duration;
            if !self.entry_after_fade {
                add(
                    t,
                    "[Master]",
                    "crossfader",
                    Self::side(self.from_deck)
                        + (Self::side(self.to_deck) - Self::side(self.from_deck)) * p,
                );
            }
            add(t, &out, "volume", 1. - p);
        }
        if self.entry_after_fade {
            // A reaches zero before the single side switch. With explicit lead,
            // BOTH decks bypass the crossfader (orientation CENTER), verified in prepare.
            // Thus an early B is audible without cutting A; restore orientation only later.
            if let Some(beats) = self.crossfade_beats {
                let start = hold + self.crossfade_start_beats * 60. / self.bpm;
                let fade = beats * 60. / self.bpm;
                let steps = (fade / 0.05).ceil() as usize;
                for i in 0..=steps {
                    let p = i as f64 / steps as f64;
                    add(
                        start + p * fade,
                        "[Master]",
                        "crossfader",
                        Self::side(self.from_deck)
                            + (Self::side(self.to_deck) - Self::side(self.from_deck)) * p,
                    );
                }
            } else {
                add(
                    hold + duration,
                    "[Master]",
                    "crossfader",
                    Self::side(self.to_deck),
                );
            }
            let start = (hold + duration - self.incoming_lead_beats * 60. / self.bpm).max(0.);
            let fade = self.incoming_fade_beats.unwrap_or(self.beats) * 60. / self.bpm;
            add(start, &inc, "play", 1.);
            if self.tempo_lock {
                // One tempo match, no lasting sync mode; released with the phase press.
                add(start + TEMPO_LOCK_DELAY, &inc, "beatsync_tempo", 1.);
                add(
                    start + PHASE_LOCK_DELAY + PHASE_LOCK_PULSE,
                    &inc,
                    "beatsync_tempo",
                    0.,
                );
            }
            if self.phase_lock {
                // Grid phase, once: no lasting sync mode, no seek of our own.
                add(start + PHASE_LOCK_DELAY, &inc, "beatsync_phase", 1.);
                add(
                    start + PHASE_LOCK_DELAY + PHASE_LOCK_PULSE,
                    &inc,
                    "beatsync_phase",
                    0.,
                );
            }
            let incoming_steps = (fade / 0.05).ceil() as usize;
            for i in 0..=incoming_steps {
                let p = i as f64 / incoming_steps as f64;
                add(start + p * fade, &inc, "volume", p);
            }
        }
        let begin = (hold + self.effect_start_beat * 60. / self.bpm).max(0.);
        let rise = self.filter_rise_beats * 60. / self.bpm;
        add(begin, &unit, "mix", self.wet);
        let n = (rise / 0.05).ceil() as usize;
        for i in 0..=n {
            let p = i as f64 / n as f64;
            add(
                begin + p * rise,
                &filter,
                "super1",
                0.5 + (self.filter_peak - 0.5) * p,
            );
        }
        if let (Some(start), Some(length)) = (self.band_out_start_beat, self.band_out_beats) {
            let leave = hold + start * 60. / self.bpm;
            let fade = length * 60. / self.bpm;
            let n = (fade / 0.05).ceil() as usize;
            for i in 0..=n {
                let p = i as f64 / n as f64;
                for lane in (1..=STEM_LANES).filter(|lane| *lane != VOICE_LANE) {
                    add(leave + p * fade, &self.stem(lane), "volume", 1. - p);
                }
            }
        }
        let end = hold + (self.beats + self.tail_beats) * 60. / self.bpm;
        add(end, &out, "play", 0.);
        add(end, &unit, "mix", 0.);
        add(end, &filter, "super1", 0.5);
        events.sort_by(|a, b| a.seconds.total_cmp(&b.seconds));
        ensure!(events.len() <= 5000, "too many events");
        Ok(events)
    }
}
fn check(api: &mut impl Controls, g: &str, k: &str, want: f64, tol: f64) -> Result<()> {
    let actual = api.get(g, k)?;
    ensure!(
        actual.is_finite() && (actual - want).abs() <= tol,
        "unprepared {g},{k}: {actual} != {want}"
    );
    Ok(())
}
/// Read-only prepared checks, deliberately performed BEFORE the source anchor.
pub fn prepare(api: &mut impl Controls, s: &Score) -> Result<()> {
    s.compile()?;
    check(api, "[AutoDJ]", "enabled", 0., 0.)?;
    for deck in 1..=4 {
        check(
            api,
            &format!("[Channel{deck}]"),
            "play",
            if deck == s.from_deck { 1. } else { 0. },
            0.,
        )?;
    }
    let out = s.out();
    let inc = s.inc();
    let unit = s.unit();
    let slot = s.slot();
    for (g, d, sr, end, play) in [
        (&out, s.out_duration, s.out_sr, s.out_loop_end, 1.),
        (&inc, s.in_duration, s.in_sr, s.in_loop_end, 0.),
    ] {
        for (k, v) in [
            ("track_loaded", 1.),
            ("play", play),
            ("mute", 0.),
            (
                "volume",
                if g == &inc && s.entry_after_fade {
                    0.
                } else {
                    1.
                },
            ),
            ("loop_enabled", 1.),
            ("loop_start_position", 0.),
            ("loop_end_position", end),
            ("reverse", 0.),
            ("reverseroll", 0.),
            ("slip_enabled", 0.),
            ("scratch2_enable", 0.),
            ("vinylcontrol_enabled", 0.),
            ("sync_enabled", 0.),
            ("quantize", 0.),
            ("pitch_adjust", 0.),
        ] {
            check(api, g, k, v, 1e-6)?;
        }
        if s.phase_lock && g == &inc {
            // The lock is a 0 -> 1 edge; a button already held would not fire.
            check(api, g, "beatsync_phase", 0., 0.)?;
        }
        if s.tempo_lock && g == &inc {
            check(api, g, "beatsync_tempo", 0., 0.)?;
        }
        if s.crossfade_beats.is_some() {
            check(
                api,
                g,
                "orientation",
                if g == "[Channel1]" { 0. } else { 2. },
                0.,
            )?;
        } else if s.incoming_lead_beats > 0. {
            check(api, g, "orientation", 1., 0.)?;
        }
        check(api, g, "duration", d, 0.001)?;
        check(api, g, "track_samplerate", sr, 0.1)?;
    }
    if s.band_out_beats.is_some() {
        // The deck must really hold separated parts, all of them sounding.
        check(api, &out, "stem_count", f64::from(STEM_LANES), 0.)?;
        for lane in 1..=STEM_LANES {
            check(api, &s.stem(lane), "volume", 1., 1e-6)?;
            check(api, &s.stem(lane), "mute", 0., 0.)?;
        }
    }
    check(api, &out, "rate_ratio", 1., 1e-6)?;
    check(api, &out, "bpm", s.bpm, 0.1)?;
    check(
        api,
        &inc,
        "playposition",
        s.in_cue / s.in_duration,
        0.03 / s.in_duration,
    )?;
    let position = api.get(&out, "playposition")? * s.out_duration;
    ensure!(
        position.is_finite()
            && position >= 0.
            && position + s.seconds() + 2. * 60. / s.bpm + s.max_late_seconds < s.out_duration,
        "outgoing source lacks handoff margin"
    );
    check(
        api,
        "[Master]",
        "crossfader",
        Score::side(s.from_deck),
        1e-6,
    )?;
    check(api, &s.filter(), "enabled", 1., 0.)?;
    check(api, &s.filter(), "super1", 0.5, 1e-6)?;
    for (k, v) in [("enabled", 1.), ("mix_mode", 0.), ("mix", 0.)] {
        check(api, &unit, k, v, 1e-6)?;
    }
    for (k, v) in [
        ("loaded", 1.),
        ("enabled", 1.),
        ("parameter1", s.echo_beats),
        ("parameter2", s.feedback),
        ("parameter3", 0.),
        ("parameter4", 1.),
        ("button_parameter1", 1.),
        ("button_parameter2", 0.),
    ] {
        check(api, &slot, k, v, 1e-6)?;
    }
    for d in 1..=4 {
        check(
            api,
            &unit,
            &format!("group_[Channel{d}]_enable"),
            if d == s.from_deck { 1. } else { 0. },
            0.,
        )?;
    }
    for route in ["[Master]", "[Headphone]"] {
        check(api, &unit, &format!("group_{route}_enable"), 0., 0.)?;
    }
    for sl in 1..=3 {
        if sl != s.slot {
            check(
                api,
                &format!("[EffectRack1_EffectUnit{}_Effect{sl}]", s.unit),
                "enabled",
                0.,
                0.,
            )?;
        }
    }
    for (count_key, prefix) in [
        ("num_samplers", "Sampler"),
        ("num_microphones", "Microphone"),
        ("num_auxiliaries", "Auxiliary"),
    ] {
        let count = api.get("[Master]", count_key)?;
        ensure!(
            count.is_finite() && count.fract() == 0. && (0. ..=64.).contains(&count),
            "invalid channel inventory"
        );
        for n in 1..=count as u8 {
            let route = if prefix == "Microphone" && n == 1 {
                "[Microphone]".to_owned()
            } else {
                format!("[{prefix}{n}]")
            };
            check(api, &unit, &format!("group_{route}_enable"), 0., 0.)?;
        }
    }
    Ok(())
}

pub fn execute(api: &mut impl Controls, clock: &mut impl Clock, s: &Score) -> Result<()> {
    prepare(api, s)?;
    let epoch = clock.now();
    execute_at(api, clock, s, epoch)
}

/// Called only after prepare; epoch is calibrated to the source anchor, not
/// reset after setup/IPC delays. Delayed GO therefore aborts, never shifts music.
pub fn execute_at(
    api: &mut impl Controls,
    clock: &mut impl Clock,
    s: &Score,
    epoch: f64,
) -> Result<()> {
    ensure!(epoch.is_finite() && epoch >= 0., "invalid armed epoch");
    let events = s.compile()?;
    let out = s.out();
    let inc = s.inc();
    let result: Result<()> = (|| {
        for e in events {
            let deadline = epoch + e.seconds;
            if clock.now() < deadline {
                clock.sleep(deadline - clock.now())?;
            }
            ensure!(
                clock.now() - deadline <= s.max_late_seconds,
                "late handoff event {},{} at {:.3}s by {:.1}ms",
                e.group,
                e.key,
                e.seconds,
                (clock.now() - deadline) * 1000.
            );
            let before = clock.now();
            api.set(&e.group, &e.key, e.value)?;
            ensure!(
                clock.now() - deadline <= s.max_late_seconds,
                "late handoff acknowledgement {},{} at {:.3}s by {:.1}ms (request RTT {:.1}ms, dispatch lag {:.1}ms)",
                e.group,
                e.key,
                e.seconds,
                (clock.now() - deadline) * 1000.,
                (clock.now() - before) * 1000.,
                (before - deadline) * 1000.
            );
            if e.key == "mix" && e.value > 0. {
                eprintln!(
                    "COMBO1 FX ACTIVE: wet{} on {} at handoff {:.3}s",
                    e.value, out, e.seconds
                );
            }
            if e.group == s.stem(1) && e.value == 0. {
                eprintln!(
                    "COMBO1 VOICE ALONE: drums, bass and music of {} gone at handoff {:.3}s",
                    out, e.seconds
                );
            }
            if e.group == inc && e.key == "beatsync_tempo" && e.value == 1. {
                eprintln!(
                    "COMBO1 TEMPO LOCK: {} tempo matched once to {} at handoff {:.3}s",
                    inc, out, e.seconds
                );
            }
            if e.group == inc && e.key == "beatsync_phase" && e.value == 1. {
                eprintln!(
                    "COMBO1 BEAT LOCK: {} beat phase aligned once to {} at handoff {:.3}s",
                    inc, out, e.seconds
                );
            }
            if e.group == inc && e.key == "play" && e.value == 1. {
                eprintln!(
                    "COMBO1 {} ENTRY: {} at handoff {:.3}s (source separation: {})",
                    if s.incoming_lead_beats > 0. {
                        "OVERLAP"
                    } else {
                        "CLEAN"
                    },
                    inc,
                    e.seconds,
                    s.entry_after_fade && s.incoming_lead_beats == 0.
                );
            }
        }
        Ok(())
    })();
    if let Err(primary) = result {
        let mut errors = vec![primary.to_string()];
        for g in [&out, &inc] {
            for (k, v) in [("mute", 1.), ("play", 0.)] {
                if let Err(e) = api.set(g, k, v) {
                    errors.push(format!("cleanup {g},{k}: {e}"));
                }
            }
        }
        anyhow::bail!(errors.join("; "));
    }
    Ok(())
}
