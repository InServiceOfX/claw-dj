//! Experimental original-source combos; Python owns source authorization,
//! reservation, effect identity confirmation, setup, eject and restoration.
use crate::control_api::deck_group;
use crate::pitch_play::{Clock, Controls};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Combo {
    Baseline,
    EchoHighPass,
    SlipFilter,
    EchoFader,
}
#[derive(Debug, Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Score {
    pub combo: Combo,
    pub deck: u8,
    pub bpm: f64,
    pub cue_seconds: f64,
    pub source_end_seconds: f64,
    pub duration_seconds: f64,
    pub sample_rate: f64,
    #[serde(default)]
    pub phase_offset_seconds: f64,
    pub fade_beats: f64,
    pub effect_beats: f64,
    pub volume: f64,
    pub wet: f64,
    pub feedback: f64,
    pub echo_beats: f64,
    pub filter_peak: f64,
    pub roll_size: f64,
    pub gate_beats: f64,
    pub max_late_seconds: f64,
    pub unit: u8,
    pub slot: u8,
    pub deliberate_cuts: bool,
}
#[derive(Debug, Clone, Serialize)]
pub struct Event {
    pub seconds: f64,
    pub group: String,
    pub key: String,
    pub value: f64,
    /// A linear fade or filter sweep. Not a beat edge.
    pub ramp: bool,
}
fn range(v: f64, lo: f64, hi: f64, name: &str) -> Result<()> {
    ensure!(v.is_finite() && (lo..=hi).contains(&v), "invalid {name}");
    Ok(())
}
impl Score {
    pub fn unit_group(&self) -> String {
        format!("[EffectRack1_EffectUnit{}]", self.unit)
    }
    pub fn slot_group(&self) -> String {
        format!("[EffectRack1_EffectUnit{}_Effect{}]", self.unit, self.slot)
    }
    pub fn filter_group(&self) -> String {
        format!("[QuickEffectRack1_{}]", deck_group(self.deck))
    }
    pub fn has_echo(&self) -> bool {
        matches!(self.combo, Combo::EchoHighPass | Combo::EchoFader)
    }
    pub fn has_filter(&self) -> bool {
        matches!(self.combo, Combo::EchoHighPass | Combo::SlipFilter)
    }
    pub fn total_seconds(&self) -> f64 {
        (2. * self.fade_beats + self.effect_beats) * 60. / self.bpm + self.phase_offset_seconds
    }
    pub fn loop_bounds(&self) -> (f64, f64) {
        (
            (self.cue_seconds * self.sample_rate).ceil() * 2.,
            (self.source_end_seconds * self.sample_rate).floor() * 2.,
        )
    }
    pub fn roll_key(&self) -> String {
        format!("beatlooproll_{}_activate", self.roll_size)
    }
    pub fn compile(&self) -> Result<Vec<Event>> {
        ensure!(
            (1..=4).contains(&self.deck)
                && (1..=4).contains(&self.unit)
                && (1..=3).contains(&self.slot),
            "invalid deck/unit/slot"
        );
        for (v, lo, hi, n) in [
            (self.bpm, 40., 200., "bpm"),
            (self.sample_rate, 8000., 192000., "sample rate"),
            (self.fade_beats, 16., 64., "fade beats"),
            (self.effect_beats, 4., 16., "effect beats"),
            (self.volume, 0.01, 0.5, "volume"),
            (self.wet, 0., 0.7, "wet"),
            (self.feedback, 0., 0.65, "feedback"),
            (self.filter_peak, 0.5, 0.85, "filter peak"),
            (self.max_late_seconds, 0.005, 0.1, "lateness"),
        ] {
            range(v, lo, hi, n)?;
        }
        ensure!(
            [0.125, 0.25, 0.5, 1.].contains(&self.roll_size),
            "invalid roll size"
        );
        ensure!(
            [0.25, 0.5, 1., 2.].contains(&self.gate_beats),
            "invalid gate beats"
        );
        ensure!(
            [0.25, 0.5, 0.75, 1., 1.25, 1.5, 1.75, 2.].contains(&self.echo_beats),
            "invalid echo beats"
        );
        ensure!(
            self.duration_seconds.is_finite() && self.duration_seconds > 0.,
            "invalid duration"
        );
        range(self.cue_seconds, 0., self.duration_seconds, "cue")?;
        range(
            self.source_end_seconds,
            self.cue_seconds,
            self.duration_seconds,
            "source end",
        )?;
        ensure!(
            self.combo != Combo::EchoFader || self.deliberate_cuts,
            "echo_fader requires explicit deliberate_cuts"
        );
        let beat = 60. / self.bpm;
        range(self.phase_offset_seconds, 0., 4. * beat, "phase offset")?;
        let total = self.total_seconds();
        ensure!(
            total <= 200.
                && self.cue_seconds + total + 2. * beat + self.max_late_seconds
                    < self.source_end_seconds,
            "experiment reaches source boundary or exceeds 200s"
        );
        let (g, filter, unit) = (
            deck_group(self.deck),
            self.filter_group(),
            self.unit_group(),
        );
        let mut events = Vec::new();
        let mut add = |seconds: f64, group: &str, key: &str, value: f64, ramp: bool| {
            events.push(Event {
                seconds,
                group: group.into(),
                key: key.into(),
                value,
                ramp,
            })
        };
        let a = self.fade_beats * beat;
        let effect_start = a + self.phase_offset_seconds;
        let b = effect_start + self.effect_beats * beat;
        // Linear 20Hz faders obey the normal gentle rule, in every mode.
        for (start, from, to) in [(0., 0., self.volume), (b, self.volume, 0.)] {
            let steps = (a / 0.05).ceil() as usize;
            for i in 0..=steps {
                let x = i as f64 / steps as f64;
                add(start + x * a, &g, "volume", from + (to - from) * x, true);
            }
        }
        if self.has_echo() {
            add(effect_start, &unit, "mix", self.wet, false);
            // Retain routing through fade-out so a confirmed post-fader tail can ring.
            add(total, &unit, "mix", 0., false);
        }
        if self.has_filter() {
            let steps = ((b - effect_start) / 0.05).ceil() as usize;
            for i in 0..=steps {
                let x = i as f64 / steps as f64;
                let triangle = 1. - (2. * x - 1.).abs();
                add(
                    effect_start + (b - effect_start) * x,
                    &filter,
                    "super1",
                    0.5 + (self.filter_peak - 0.5) * triangle,
                    true,
                );
            }
        }
        match self.combo {
            Combo::EchoFader => {
                let mut t = effect_start;
                while t < b - 1e-9 {
                    add(t, &g, "volume", 0., false);
                    add(
                        (t + self.gate_beats * beat / 2.).min(b),
                        &g,
                        "volume",
                        self.volume,
                        false,
                    );
                    t += self.gate_beats * beat;
                }
                add(b, &g, "volume", self.volume, false);
            }
            Combo::SlipFilter => {
                let mut t = effect_start;
                while t + 2. * beat <= b + 1e-9 {
                    add(t, &g, &self.roll_key(), 1., false);
                    add(t + beat, &g, &self.roll_key(), 0., false);
                    // Mixxx restores old loop POINTS but leaves loop_enabled off.
                    add(t + beat, &g, "loop_enabled", 1., false);
                    t += 2. * beat;
                }
            }
            _ => {}
        }
        events.sort_by(|a, b| a.seconds.total_cmp(&b.seconds));
        ensure!(events.len() <= 5000, "too many events");
        Ok(events)
    }
}
fn check(api: &mut impl Controls, g: &str, k: &str, expected: f64, tolerance: f64) -> Result<()> {
    let actual = api.get(g, k)?;
    ensure!(
        actual.is_finite() && (actual - expected).abs() <= tolerance,
        "unprepared {g},{k}: {actual} != {expected}"
    );
    Ok(())
}
/// Internal protocol: requires Python's source and effect-identity preflight.
/// Successful control ACKs are not sample-accurate engine/audio verification.
pub fn execute(api: &mut impl Controls, clock: &mut impl Clock, score: &Score) -> Result<()> {
    let events = score.compile()?;
    let g = deck_group(score.deck);
    check(api, "[AutoDJ]", "enabled", 0., 0.)?;
    for d in 1..=4 {
        check(api, &deck_group(d), "play", 0., 0.)?;
    }
    for (k, v) in [
        ("track_loaded", 1.),
        ("mute", 1.),
        ("volume", 0.),
        ("loop_enabled", 1.),
        ("keylock", 1.),
        ("rate_ratio", 1.),
        ("sync_enabled", 0.),
        ("quantize", 0.),
        ("reverse", 0.),
        ("reverseroll", 0.),
        ("slip_enabled", 0.),
        ("scratch2_enable", 0.),
        ("vinylcontrol_enabled", 0.),
    ] {
        check(api, &g, k, v, 1e-6)?;
    }
    check(api, &g, "duration", score.duration_seconds, 0.001)?;
    check(api, &g, "track_samplerate", score.sample_rate, 0.1)?;
    check(api, &g, "bpm", score.bpm, 0.1)?;
    check(
        api,
        &g,
        "playposition",
        score.cue_seconds / score.duration_seconds,
        0.03 / score.duration_seconds,
    )?;
    let (lo, hi) = score.loop_bounds();
    check(api, &g, "loop_start_position", lo, 0.1)?;
    check(api, &g, "loop_end_position", hi, 0.1)?;
    if score.has_filter() {
        check(api, &score.filter_group(), "enabled", 1., 0.)?;
        check(api, &score.filter_group(), "super1", 0.5, 1e-6)?;
    }
    if score.has_echo() {
        let u = score.unit_group();
        let e = score.slot_group();
        for (k, v) in [("enabled", 1.), ("mix", 0.), ("mix_mode", 0.)] {
            check(api, &u, k, v, 1e-6)?;
        }
        for d in 1..=4 {
            check(
                api,
                &u,
                &format!("group_{}_enable", deck_group(d)),
                if d == score.deck { 1. } else { 0. },
                0.,
            )?;
        }
        for (k, v) in [
            ("loaded", 1.),
            ("enabled", 1.),
            ("parameter1", score.echo_beats),
            ("parameter2", score.feedback),
            ("parameter3", 0.),
            ("parameter4", 1.),
            ("button_parameter1", 1.),
            ("button_parameter2", 0.),
        ] {
            check(api, &e, k, v, 1e-6)?;
        }
        for s in 1..=3 {
            if s != score.slot {
                check(
                    api,
                    &format!("[EffectRack1_EffectUnit{}_Effect{s}]", score.unit),
                    "enabled",
                    0.,
                    0.,
                )?;
            }
        }
    }
    // Epoch before Play/unmute: include acknowledgement latency, not accumulated sleeps.
    // Prepared volume0 prevents an attack while the transport starts.
    let epoch = clock.now();
    let outcome: Result<()> = (|| {
        api.set(&g, "mute", 0.)?;
        api.set(&g, "play", 1.)?;
        for e in events {
            let deadline = epoch + e.seconds;
            let remaining = deadline - clock.now();
            if remaining > 0. {
                clock.sleep(remaining)?;
            }
            ensure!(
                clock.now() - deadline <= score.max_late_seconds,
                "late combo event {},{} at {:.3}s by {:.1}ms; abort without catch-up",
                e.group,
                e.key,
                e.seconds,
                (clock.now() - deadline) * 1000.
            );
            api.set(&e.group, &e.key, e.value)?;
            // The installed Mixxx often takes 50–100ms to acknowledge one
            // volume or filter step while audio is playing. That is a slow
            // fader reply, not a missed beat. Chops, rolls and echo edges
            // still use max_late_seconds.
            let ack_limit = if e.ramp {
                score.max_late_seconds.max(0.15)
            } else {
                score.max_late_seconds
            };
            ensure!(
                clock.now() - deadline <= ack_limit,
                "late combo acknowledgement {},{} at {:.3}s by {:.1}ms",
                e.group,
                e.key,
                e.seconds,
                (clock.now() - deadline) * 1000.
            );
        }
        Ok(())
    })();
    let mut errors = Vec::new();
    if let Err(e) = outcome {
        errors.push(e.to_string());
    }
    for (k, v) in [("mute", 1.), ("play", 0.)] {
        if let Err(e) = api.set(&g, k, v) {
            errors.push(format!("cleanup {k}: {e}"));
        }
    }
    if score.combo == Combo::SlipFilter {
        let safe = matches!(api.get(&g,"mute"),Ok(v) if v==1.)
            && matches!(api.get(&g,"play"),Ok(v) if v==0.);
        if safe {
            for (k, v) in [
                (score.roll_key(), 0.),
                ("loop_enabled".into(), 1.),
                ("slip_enabled".into(), 0.),
            ] {
                if let Err(e) = api.set(&g, &k, v) {
                    errors.push(format!("cleanup {k}: {e}"));
                }
            }
        } else {
            errors.push(
                "retained roll: cannot verify muted/stopped; parent must eject safely".into(),
            );
        }
    }
    ensure!(errors.is_empty(), "{}", errors.join("; "));
    Ok(())
}
