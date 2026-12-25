use anyhow::{Result, bail};
use clawdj::{
    fx_handoff::{Score, execute},
    pitch_play::{Clock, Controls},
};
use std::{cell::Cell, collections::HashMap, rc::Rc};
fn score() -> Score {
    serde_json::from_str(include_str!(
        "../../../tests/fixtures/fx_handoff_score.json"
    ))
    .unwrap()
}
struct Fake {
    values: HashMap<(String, String), f64>,
    writes: Vec<(String, String, f64)>,
    now: Rc<Cell<f64>>,
    latency: f64,
    fail_mute: bool,
}
impl Fake {
    fn put(&mut self, g: &str, k: &str, v: f64) {
        self.values.insert((g.into(), k.into()), v);
    }
    fn prepared(s: &Score, now: Rc<Cell<f64>>) -> Self {
        let mut f = Self {
            values: HashMap::new(),
            writes: vec![],
            now,
            latency: 0.,
            fail_mute: false,
        };
        f.put("[AutoDJ]", "enabled", 0.);
        f.put("[Master]", "crossfader", 1.);
        for k in ["num_samplers", "num_microphones", "num_auxiliaries"] {
            f.put("[Master]", k, 0.);
        }
        for d in 1..=4 {
            f.put(
                &format!("[Channel{d}]"),
                "play",
                if d == s.from_deck { 1. } else { 0. },
            );
        }
        for (d, dur, sr, end, pos) in [
            (
                s.from_deck,
                s.out_duration,
                s.out_sr,
                s.out_loop_end,
                190. / s.out_duration,
            ),
            (
                s.to_deck,
                s.in_duration,
                s.in_sr,
                s.in_loop_end,
                s.in_cue / s.in_duration,
            ),
        ] {
            let g = format!("[Channel{d}]");
            for (k, v) in [
                ("track_loaded", 1.),
                ("mute", 0.),
                (
                    "volume",
                    if s.entry_after_fade && d == s.to_deck {
                        0.
                    } else {
                        1.
                    },
                ),
                ("loop_enabled", 1.),
                ("loop_start_position", 0.),
                ("loop_end_position", end),
                ("duration", dur),
                ("track_samplerate", sr),
                ("playposition", pos),
                ("rate_ratio", 1.),
                ("bpm", s.bpm),
                ("reverse", 0.),
                ("reverseroll", 0.),
                ("slip_enabled", 0.),
                ("scratch2_enable", 0.),
                ("vinylcontrol_enabled", 0.),
                ("sync_enabled", 0.),
                ("quantize", 0.),
                ("pitch_adjust", 0.),
            ] {
                f.put(&g, k, v);
            }
            if s.incoming_lead_beats > 0. {
                f.put(&g, "orientation", 1.);
            }
            if s.band_out_beats.is_some() && d == s.from_deck {
                f.put(&g, "stem_count", 4.);
                for lane in 1..=4 {
                    f.put(&format!("[Channel{d}_Stem{lane}]"), "volume", 1.);
                    f.put(&format!("[Channel{d}_Stem{lane}]"), "mute", 0.);
                }
            }
        }
        let u = format!("[EffectRack1_EffectUnit{}]", s.unit);
        for (k, v) in [("enabled", 1.), ("mix_mode", 0.), ("mix", 0.)] {
            f.put(&u, k, v);
        }
        for d in 1..=4 {
            f.put(
                &u,
                &format!("group_[Channel{d}]_enable"),
                if d == s.from_deck { 1. } else { 0. },
            );
        }
        for route in ["[Master]", "[Headphone]"] {
            f.put(&u, &format!("group_{route}_enable"), 0.);
        }
        for sl in 1..=3 {
            f.put(
                &format!("[EffectRack1_EffectUnit{}_Effect{sl}]", s.unit),
                "enabled",
                if sl == s.slot { 1. } else { 0. },
            );
        }
        let e = format!("[EffectRack1_EffectUnit{}_Effect{}]", s.unit, s.slot);
        for (k, v) in [
            ("loaded", 1.),
            ("parameter1", s.echo_beats),
            ("parameter2", s.feedback),
            ("parameter3", 0.),
            ("parameter4", 1.),
            ("button_parameter1", 1.),
            ("button_parameter2", 0.),
        ] {
            f.put(&e, k, v);
        }
        let g = format!("[QuickEffectRack1_[Channel{}]]", s.from_deck);
        f.put(&g, "enabled", 1.);
        f.put(&g, "super1", 0.5);
        f
    }
}
impl Controls for Fake {
    fn get(&mut self, g: &str, k: &str) -> Result<f64> {
        self.values
            .get(&(g.into(), k.into()))
            .copied()
            .ok_or_else(|| anyhow::anyhow!("missing {g},{k}"))
    }
    fn set(&mut self, g: &str, k: &str, v: f64) -> Result<()> {
        self.writes.push((g.into(), k.into(), v));
        self.now.set(self.now.get() + self.latency);
        if self.fail_mute && k == "mute" {
            bail!("mute failed");
        }
        self.put(g, k, v);
        Ok(())
    }
}
struct Time {
    now: Rc<Cell<f64>>,
    jitter: f64,
}
impl Clock for Time {
    fn now(&self) -> f64 {
        self.now.get()
    }
    fn sleep(&mut self, seconds: f64) -> Result<()> {
        self.now.set(self.now.get() + seconds + self.jitter);
        Ok(())
    }
}
#[test]
fn compiled_gentle_handoff_has_outgoing_only_fx_and_tail_before_reset() {
    let s = score();
    let es = s.compile().unwrap();
    let fade = s.beats * 60. / s.bpm;
    let volumes: Vec<_> = es.iter().filter(|e| e.key == "volume").collect();
    for w in volumes.windows(2) {
        let dt = w[1].seconds - w[0].seconds;
        if dt > 0. {
            assert!((w[1].value - w[0].value).abs() / dt * 60. / s.bpm <= 1. / 16. + 1e-9);
        }
    }
    assert!(
        es.iter()
            .filter(|e| e.group == "[Channel1]")
            .all(|e| e.key == "play" || e.key == "beatsync")
    );
    assert!(
        !es.iter()
            .any(|e| e.key == "playposition" || e.key.contains("beatjump"))
    );
    let stop = es
        .iter()
        .position(|e| e.group == "[Channel2]" && e.key == "play" && e.value == 0.)
        .unwrap();
    assert!(es[stop].seconds > fade);
    assert!(
        es[stop + 1..]
            .iter()
            .any(|e| e.key == "super1" && e.value == 0.5)
    );
    assert!(
        es.iter()
            .filter(|e| e.key == "super1" && e.seconds >= 14.4 && e.seconds < s.seconds())
            .all(|e| e.value >= 0.65 - 1e-9)
    );
}
#[test]
fn success_keeps_incoming_playing_and_stops_outgoing() {
    let s = score();
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    let mut t = Time { now, jitter: 0. };
    execute(&mut f, &mut t, &s).unwrap();
    assert_eq!(f.get("[Channel1]", "play").unwrap(), 1.);
    assert_eq!(f.get("[Channel2]", "play").unwrap(), 0.);
    assert_eq!(f.get("[Master]", "crossfader").unwrap(), -1.);
}
#[test]
fn every_missing_readback_is_zero_write_refusal() {
    let s = score();
    let now = Rc::new(Cell::new(0.));
    let base = Fake::prepared(&s, now.clone());
    // Only required controls: extra incoming bpm/rate are not read by the executor.
    for key in base.values.keys() {
        if key.0 == "[Channel1]" && (key.1 == "bpm" || key.1 == "rate_ratio") {
            continue;
        }
        let mut f = Fake::prepared(&s, now.clone());
        f.values.remove(key);
        let mut t = Time {
            now: now.clone(),
            jitter: 0.,
        };
        assert!(execute(&mut f, &mut t, &s).is_err(), "{key:?}");
        assert!(f.writes.is_empty(), "{key:?}");
    }
}
#[test]
fn ack_or_clock_stall_aborts_and_independently_stops_both() {
    for ack in [true, false] {
        let s = score();
        let now = Rc::new(Cell::new(0.));
        let mut f = Fake::prepared(&s, now.clone());
        if ack {
            f.latency = 0.11;
        }
        f.fail_mute = true;
        let mut t = Time {
            now,
            jitter: if ack { 0. } else { 0.11 },
        };
        assert!(execute(&mut f, &mut t, &s).is_err());
        for g in ["[Channel1]", "[Channel2]"] {
            assert!(
                f.writes
                    .iter()
                    .any(|(group, key, v)| group == g && key == "play" && *v == 0.)
            );
        }
    }
}
#[test]
fn separated_exit_never_has_two_foreground_beds_and_both_fades_are_gentle() {
    let mut s = score();
    s.entry_after_fade = true;
    s.beats = 16.;
    s.effect_start_beat = 8.;
    s.filter_rise_beats = 4.;
    let events = s.compile().unwrap();
    let mut av = 1.;
    let mut bv = 0.;
    let mut bp = false;
    let switches: Vec<_> = events.iter().filter(|e| e.key == "crossfader").collect();
    assert_eq!(switches.len(), 1);
    assert_eq!(switches[0].seconds, 9.6);
    assert!(
        !events
            .iter()
            .any(|e| e.key == "beatsync" || e.key == "playposition")
    );
    for e in &events {
        if e.group == "[Channel2]" && e.key == "volume" {
            av = e.value;
        }
        if e.group == "[Channel1]" && e.key == "volume" {
            bv = e.value;
        }
        if e.group == "[Channel1]" && e.key == "play" && e.value == 1. {
            bp = true;
            assert_eq!(av, 0.);
        }
        assert!(
            !(av > 0. && bp && bv > 0.),
            "foreground sources overlap at {}",
            e.seconds
        );
    }
    for g in ["[Channel1]", "[Channel2]"] {
        let gain: Vec<_> = events
            .iter()
            .filter(|e| e.group == g && e.key == "volume")
            .collect();
        for w in gain.windows(2) {
            assert!(
                (w[1].value - w[0].value).abs() / (w[1].seconds - w[0].seconds) * 60. / s.bpm
                    <= 1. / 16. + 1e-9
            );
        }
    }
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    let mut t = Time { now, jitter: 0. };
    execute(&mut f, &mut t, &s).unwrap();
    assert_eq!(f.get("[Channel1]", "play").unwrap(), 1.);
    assert_eq!(f.get("[Channel1]", "volume").unwrap(), 1.);
    assert_eq!(f.get("[Channel2]", "play").unwrap(), 0.);
}
#[test]
fn armed_epoch_does_not_hide_delayed_dispatch_by_resetting_the_clock() {
    let s = score();
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    clawdj::fx_handoff::prepare(&mut f, &s).unwrap();
    assert!(f.writes.is_empty());
    now.set(0.15);
    let mut t = Time { now, jitter: 0. };
    assert!(clawdj::fx_handoff::execute_at(&mut f, &mut t, &s, 0.).is_err());
    assert!(!f.writes.iter().any(|(_, k, v)| k == "play" && *v == 1.));
    for g in ["[Channel1]", "[Channel2]"] {
        assert_eq!(f.get(g, "play").unwrap(), 0.);
    }
}
#[test]
fn explicit_early_entry_and_slower_fade_keep_gentle_gains_and_safe_routing() {
    let mut s = score();
    s.entry_after_fade = true;
    s.beats = 16.;
    s.effect_start_beat = 8.;
    s.filter_rise_beats = 4.;
    s.incoming_lead_beats = 4.;
    s.incoming_fade_beats = Some(24.);
    let es = s.compile().unwrap();
    let start = es
        .iter()
        .find(|e| e.group == "[Channel1]" && e.key == "play" && e.value == 1.)
        .unwrap();
    assert!((start.seconds - 7.2).abs() < 1e-9);
    assert!((s.seconds() - 21.6).abs() < 1e-9);
    let cf: Vec<_> = es.iter().filter(|e| e.key == "crossfader").collect();
    assert_eq!(cf.len(), 1);
    assert_eq!(cf[0].seconds, 9.6);
    assert!(
        !es.iter()
            .any(|e| e.key == "beatsync" || e.key == "orientation" || e.key == "playposition")
    );
    for g in ["[Channel1]", "[Channel2]"] {
        let gains: Vec<_> = es
            .iter()
            .filter(|e| e.group == g && e.key == "volume")
            .collect();
        for w in gains.windows(2) {
            assert!(
                (w[1].value - w[0].value).abs() / (w[1].seconds - w[0].seconds) * 60. / s.bpm
                    <= 1. / 16. + 1e-9
            );
        }
    }
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    let mut t = Time {
        now: now.clone(),
        jitter: 0.,
    };
    f.put("[Channel1]", "orientation", 2.);
    assert!(execute(&mut f, &mut t, &s).is_err());
    assert!(f.writes.is_empty());
    f.put("[Channel1]", "orientation", 1.);
    execute(&mut f, &mut t, &s).unwrap();
    assert_eq!(f.get("[Channel1]", "play").unwrap(), 1.);
    assert_eq!(f.get("[Channel1]", "volume").unwrap(), 1.);
    assert_eq!(f.get("[Channel2]", "play").unwrap(), 0.);
    for bad in [-1., 16.00001, 17., f64::NAN] {
        s.incoming_lead_beats = bad;
        assert!(s.compile().is_err());
    }
    s.incoming_lead_beats = 4.;
    for bad in [8., 65., f64::NAN] {
        s.incoming_fade_beats = Some(bad);
        assert!(s.compile().is_err());
    }
    s.incoming_fade_beats = None;
    s.entry_after_fade = false;
    assert!(s.compile().is_err());
}

#[test]
fn earlier_entries_follow_the_same_epoch_and_keep_cue_and_gentle_rise() {
    for (lead, expected) in [(10., 3.6), (12., 2.4), (16., 0.)] {
        let mut s = score();
        s.entry_after_fade = true;
        s.beats = 16.;
        s.effect_start_beat = 8.;
        s.filter_rise_beats = 4.;
        s.incoming_lead_beats = lead;
        s.incoming_fade_beats = Some(32.);
        let events = s.compile().unwrap();
        let start = events
            .iter()
            .find(|e| e.group == "[Channel1]" && e.key == "play" && e.value == 1.)
            .unwrap();
        assert!((start.seconds - expected).abs() < 1e-8);
        let fade: Vec<_> = events
            .iter()
            .filter(|e| e.group == "[Channel1]" && e.key == "volume")
            .collect();
        assert!((fade.first().unwrap().seconds - expected).abs() < 1e-8);
        assert!((fade.last().unwrap().seconds - (expected + 19.2)).abs() < 1e-8);
        assert!(
            !events
                .iter()
                .any(|e| matches!(e.key.as_str(), "beatsync" | "playposition"))
        );
    }
}

#[test]
fn automatic_crossfade_is_independent_and_checks_actual_routing() {
    let mut s = score();
    s.entry_after_fade = true;
    s.incoming_lead_beats = 4.;
    s.incoming_fade_beats = Some(44.);
    s.crossfade_start_beats = 4.;
    s.crossfade_beats = Some(24.);
    let events = s.compile().unwrap();
    let cross: Vec<_> = events.iter().filter(|e| e.key == "crossfader").collect();
    assert!((cross.first().unwrap().seconds - 2.4).abs() < 1e-8);
    assert!((cross.last().unwrap().seconds - 16.8).abs() < 1e-8);
    assert_eq!(cross.first().unwrap().value, 1.); // fixture outgoing deck2
    assert_eq!(cross.last().unwrap().value, -1.);
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    f.put("[Channel2]", "playposition", 0.1);
    let mut t = Time { now, jitter: 0. };
    // Center bypass is NOT valid for an actual crossfade.
    assert!(execute(&mut f, &mut t, &s).is_err());
    assert!(f.writes.is_empty());
    f.put("[Channel1]", "orientation", 0.);
    f.put("[Channel2]", "orientation", 2.);
    execute(&mut f, &mut t, &s).unwrap();
    assert_eq!(f.get("[Master]", "crossfader").unwrap(), -1.);
    s.crossfade_beats = Some(8.);
    assert!(s.compile().is_err());
    s.crossfade_beats = None;
    assert!(s.compile().is_err());
}

#[test]
fn invalid_and_unknown_fields_refused() {
    let mut s = score();
    s.beats = 8.;
    assert!(s.compile().is_err());
    s = score();
    s.wet = 0.75;
    assert!(s.compile().is_ok());
    s.wet = 0.750001;
    assert!(s.compile().is_err());
    s = score();
    s.filter_peak = f64::NAN;
    assert!(s.compile().is_err());
    s = score();
    s.to_deck = s.from_deck;
    assert!(s.compile().is_err());
    s = score();
    s.in_cue = 200.;
    assert!(s.compile().is_err());
    let mut value = serde_json::to_value(score()).unwrap();
    value["ignored"].clone_from(&true.into());
    assert!(serde_json::from_value::<Score>(value).is_err());
}

fn overlap_score() -> Score {
    let mut s = score();
    s.entry_after_fade = true;
    s.beats = 16.;
    s.effect_start_beat = 8.;
    s.filter_rise_beats = 4.;
    s
}

#[test]
fn outgoing_hold_moves_the_whole_exit_later_and_lets_the_incoming_start_first() {
    // Incoming starts on the anchor and rises for 16 beats; the outgoing stays
    // at full for 8 beats, then makes its usual 16-beat exit with the same FX.
    let mut s = overlap_score();
    s.outgoing_hold_beats = 8.;
    s.incoming_lead_beats = 24.;
    let es = s.compile().unwrap();
    let beat = 60. / s.bpm;
    let start = es
        .iter()
        .find(|e| e.group == "[Channel1]" && e.key == "play" && e.value == 1.)
        .unwrap();
    assert!(start.seconds.abs() < 1e-9);
    let out: Vec<_> = es
        .iter()
        .filter(|e| e.group == "[Channel2]" && e.key == "volume")
        .collect();
    assert!((out.first().unwrap().seconds - 8. * beat).abs() < 1e-9);
    assert_eq!(out.first().unwrap().value, 1.);
    assert!((out.last().unwrap().seconds - 24. * beat).abs() < 1e-9);
    assert_eq!(out.last().unwrap().value, 0.);
    for w in out.windows(2) {
        assert!(
            (w[1].value - w[0].value).abs() / (w[1].seconds - w[0].seconds) * beat
                <= 1. / 16. + 1e-9
        );
    }
    let wet = es.iter().find(|e| e.key == "mix" && e.value > 0.).unwrap();
    assert!((wet.seconds - 16. * beat).abs() < 1e-9);
    let side = es.iter().find(|e| e.key == "crossfader").unwrap();
    assert!((side.seconds - 24. * beat).abs() < 1e-9);
    let stop = es
        .iter()
        .find(|e| e.group == "[Channel2]" && e.key == "play" && e.value == 0.)
        .unwrap();
    assert!((stop.seconds - 26. * beat).abs() < 1e-9);
    assert!((s.seconds() - 26. * beat).abs() < 1e-9);
    // The two gains never leave a hole: their sum stays at or above one.
    let gain = |g: &str, t: f64| {
        es.iter()
            .rev()
            .find(|e| e.group == g && e.key == "volume" && e.seconds <= t + 1e-9)
            .map_or(if g == "[Channel2]" { 1. } else { 0. }, |e| e.value)
    };
    for i in 0..=240 {
        let t = i as f64 * 0.06;
        if t <= 24. * beat {
            assert!(gain("[Channel1]", t) + gain("[Channel2]", t) >= 1. - 0.02);
        }
    }
    // No hold, no change: the default exit is the one that was approved by ear.
    let mut plain = overlap_score();
    let before: Vec<_> = plain
        .compile()
        .unwrap()
        .iter()
        .map(|e| (e.seconds, e.group.clone(), e.key.clone(), e.value))
        .collect();
    plain.outgoing_hold_beats = 0.;
    plain.phase_lock = false;
    let after: Vec<_> = plain
        .compile()
        .unwrap()
        .iter()
        .map(|e| (e.seconds, e.group.clone(), e.key.clone(), e.value))
        .collect();
    assert_eq!(before, after);
    assert!(!before.iter().any(|e| e.2 == "beatsync_phase"));
}

#[test]
fn incoming_never_starts_before_the_anchor_and_hold_is_bounded() {
    let mut s = overlap_score();
    s.incoming_lead_beats = 20.; // 4 beats before the fade, but nothing holds the outgoing
    assert!(s.compile().is_err());
    s.outgoing_hold_beats = 4.;
    assert!(s.compile().is_ok());
    s.incoming_lead_beats = 20.5;
    assert!(s.compile().is_err());
    for bad in [-1., 32.5, f64::NAN, f64::INFINITY] {
        let mut s = overlap_score();
        s.outgoing_hold_beats = bad;
        assert!(s.compile().is_err());
    }
    let mut s = overlap_score();
    s.outgoing_hold_beats = 32.;
    s.incoming_lead_beats = 48.;
    assert!(s.compile().is_ok());
    s.incoming_lead_beats = 48.5;
    assert!(s.compile().is_err());
    // Neither control exists for the old synced crossfader mode.
    let mut legacy = score();
    legacy.outgoing_hold_beats = 4.;
    assert!(legacy.compile().is_err());
    let mut legacy = score();
    legacy.phase_lock = true;
    assert!(legacy.compile().is_err());
}

#[test]
fn echo_can_switch_on_while_the_outgoing_is_still_held_at_full() {
    // Incoming and Echo both start on the anchor. The outgoing stays at full
    // for 16 beats under its own Echo, then makes its usual 16-beat exit.
    let mut s = overlap_score();
    s.outgoing_hold_beats = 16.;
    s.incoming_lead_beats = 32.;
    s.effect_start_beat = -16.;
    let es = s.compile().unwrap();
    let beat = 60. / s.bpm;
    let wet = es.iter().find(|e| e.key == "mix" && e.value > 0.).unwrap();
    assert!(wet.seconds.abs() < 1e-9);
    assert_eq!(wet.value, s.wet);
    // The outgoing is at full gain for as long as the Echo runs before the fade.
    let first_fade = es
        .iter()
        .find(|e| e.group == "[Channel2]" && e.key == "volume" && e.value < 1.)
        .unwrap();
    assert!(first_fade.seconds > 16. * beat);
    // The filter starts with the Echo and takes the same rise to its peak.
    let filter: Vec<_> = es.iter().filter(|e| e.key == "super1").collect();
    assert!(filter.first().unwrap().seconds.abs() < 1e-9);
    assert_eq!(filter.first().unwrap().value, 0.5);
    let peak = filter
        .iter()
        .find(|e| (e.value - s.filter_peak).abs() < 1e-12)
        .unwrap();
    assert!((peak.seconds - 4. * beat).abs() < 1e-9);
    // Effect and deck still end together, one tail after the fade.
    let off = es.iter().rev().find(|e| e.key == "mix").unwrap();
    assert_eq!(off.value, 0.);
    assert!((off.seconds - 34. * beat).abs() < 1e-9);
    assert!((s.seconds() - 34. * beat).abs() < 1e-9);
    // Part-way into the hold works the same; the exit itself does not move.
    s.effect_start_beat = -8.;
    let es = s.compile().unwrap();
    let wet = es.iter().find(|e| e.key == "mix" && e.value > 0.).unwrap();
    assert!((wet.seconds - 8. * beat).abs() < 1e-9);
    let first_fade = es
        .iter()
        .find(|e| e.group == "[Channel2]" && e.key == "volume" && e.value < 1.)
        .unwrap();
    assert!(first_fade.seconds > 16. * beat);
    // Never before the handoff starts, and never in the old crossfader mode.
    s.effect_start_beat = -16.5;
    assert!(s.compile().is_err());
    let mut unheld = overlap_score();
    unheld.effect_start_beat = -1.;
    assert!(unheld.compile().is_err());
    let mut legacy = score();
    legacy.effect_start_beat = -1.;
    assert!(legacy.compile().is_err());
    for bad in [-33., f64::NAN, f64::NEG_INFINITY] {
        let mut s = overlap_score();
        s.outgoing_hold_beats = 32.;
        s.incoming_lead_beats = 48.;
        s.effect_start_beat = bad;
        assert!(s.compile().is_err());
    }
    let mut longest = overlap_score();
    longest.outgoing_hold_beats = 32.;
    longest.incoming_lead_beats = 48.;
    longest.effect_start_beat = -32.;
    assert!(longest.compile().is_ok());
    // An effect start at or after the fade start is compiled exactly as before.
    let mut same = overlap_score();
    same.outgoing_hold_beats = 8.;
    same.incoming_lead_beats = 24.;
    let wet = same
        .compile()
        .unwrap()
        .into_iter()
        .find(|e| e.key == "mix" && e.value > 0.)
        .unwrap();
    assert!((wet.seconds - 16. * beat).abs() < 1e-9);
}

#[test]
fn beat_lock_is_one_phase_alignment_right_after_the_overlapped_entry() {
    let mut s = overlap_score();
    s.incoming_lead_beats = 16.;
    s.phase_lock = true;
    let es = s.compile().unwrap();
    let play = es
        .iter()
        .position(|e| e.group == "[Channel1]" && e.key == "play" && e.value == 1.)
        .unwrap();
    let locks: Vec<_> = es.iter().filter(|e| e.key == "beatsync_phase").collect();
    assert_eq!(locks.len(), 2);
    assert_eq!(
        (locks[0].group.as_str(), locks[0].value),
        ("[Channel1]", 1.)
    );
    assert_eq!(
        (locks[1].group.as_str(), locks[1].value),
        ("[Channel1]", 0.)
    );
    assert!((locks[0].seconds - (es[play].seconds + 0.1)).abs() < 1e-9);
    assert!(locks[1].seconds > locks[0].seconds);
    // The incoming is still all but silent when its position is aligned.
    let gain_at_lock = es
        .iter()
        .rev()
        .find(|e| e.group == "[Channel1]" && e.key == "volume" && e.seconds <= locks[0].seconds)
        .unwrap()
        .value;
    assert!(gain_at_lock <= 0.02);
    // Phase only: never a tempo sync, a lasting sync mode, a seek or a beat jump.
    assert!(!es.iter().any(|e| matches!(
        e.key.as_str(),
        "beatsync" | "beatsync_tempo" | "sync_enabled" | "playposition" | "rate" | "rate_ratio"
    ) || e.key.contains("beatjump")));
    // Nothing to lock to without an overlap.
    let mut separated = overlap_score();
    separated.phase_lock = true;
    assert!(separated.compile().is_err());
    // A button already held would not fire: refused before any write.
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    let mut t = Time {
        now: now.clone(),
        jitter: 0.,
    };
    f.put("[Channel1]", "orientation", 1.);
    f.put("[Channel2]", "orientation", 1.);
    f.put("[Channel1]", "beatsync_phase", 1.);
    assert!(execute(&mut f, &mut t, &s).is_err());
    assert!(f.writes.is_empty());
    f.put("[Channel1]", "beatsync_phase", 0.);
    execute(&mut f, &mut t, &s).unwrap();
    assert_eq!(f.get("[Channel1]", "beatsync_phase").unwrap(), 0.);
    assert_eq!(f.get("[Channel1]", "play").unwrap(), 1.);
    assert_eq!(f.get("[Channel2]", "play").unwrap(), 0.);
}

#[test]
fn tempo_lock_is_one_tempo_match_before_the_phase_alignment() {
    let mut s = overlap_score();
    s.incoming_lead_beats = 16.;
    s.phase_lock = true;
    s.tempo_lock = true;
    let es = s.compile().unwrap();
    let at = |key: &str, value: f64| {
        es.iter()
            .find(|e| e.group == "[Channel1]" && e.key == key && e.value == value)
            .unwrap()
            .seconds
    };
    let play = at("play", 1.);
    assert!((at("beatsync_tempo", 1.) - (play + 0.05)).abs() < 1e-9);
    assert!(at("beatsync_tempo", 1.) < at("beatsync_phase", 1.));
    assert!(at("beatsync_tempo", 0.) > at("beatsync_phase", 1.));
    assert_eq!(es.iter().filter(|e| e.key == "beatsync_tempo").count(), 2);
    // Never a lasting sync mode, never a rate write of our own.
    assert!(!es.iter().any(|e| matches!(
        e.key.as_str(),
        "beatsync" | "sync_enabled" | "rate" | "rate_ratio" | "playposition"
    )));
    // It comes with the beat lock or not at all, and never in the old mode.
    let mut alone = overlap_score();
    alone.incoming_lead_beats = 16.;
    alone.tempo_lock = true;
    assert!(alone.compile().is_err());
    let mut legacy = score();
    legacy.tempo_lock = true;
    assert!(legacy.compile().is_err());
    // A button already held would not fire: refused before any write.
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    let mut t = Time {
        now: now.clone(),
        jitter: 0.,
    };
    for g in ["[Channel1]", "[Channel2]"] {
        f.put(g, "orientation", 1.);
    }
    f.put("[Channel1]", "beatsync_phase", 0.);
    f.put("[Channel1]", "beatsync_tempo", 1.);
    assert!(execute(&mut f, &mut t, &s).is_err());
    assert!(f.writes.is_empty());
    f.put("[Channel1]", "beatsync_tempo", 0.);
    execute(&mut f, &mut t, &s).unwrap();
    assert_eq!(f.get("[Channel1]", "beatsync_tempo").unwrap(), 0.);
    assert_eq!(f.get("[Channel1]", "beatsync_phase").unwrap(), 0.);
}

/// The next song enters 48 beats before the outgoing is gone and is up after 16;
/// the outgoing's drums, bass and music leave over the 8 beats before that, and its
/// voice is alone for the last 32.
fn voice_score() -> Score {
    let mut s = overlap_score();
    s.beats = 16.;
    s.outgoing_hold_beats = 32.;
    s.incoming_lead_beats = 48.;
    s.incoming_fade_beats = Some(16.);
    s.effect_start_beat = -8.;
    s.filter_rise_beats = 4.;
    s.band_out_start_beat = Some(-24.);
    s.band_out_beats = Some(8.);
    s
}

#[test]
fn voice_carry_over_takes_the_band_out_and_never_touches_the_voice() {
    let s = voice_score();
    let beat = 60. / s.bpm;
    let events = s.compile().unwrap();
    let out = format!("[Channel{}]", s.from_deck);
    let inc = format!("[Channel{}]", s.to_deck);
    for lane in 1..=3 {
        let g = format!("[Channel{}_Stem{lane}]", s.from_deck);
        let ramp: Vec<_> = events.iter().filter(|e| e.group == g).collect();
        assert!(ramp.iter().all(|e| e.key == "volume"));
        assert_eq!((ramp[0].value, ramp[ramp.len() - 1].value), (1., 0.));
        assert!((ramp[0].seconds - 8. * beat).abs() < 1e-9);
        assert!((ramp[ramp.len() - 1].seconds - 16. * beat).abs() < 1e-9);
        assert!(
            ramp.windows(2)
                .all(|w| w[1].value < w[0].value && w[0].value - w[1].value < 0.02)
        );
    }
    let voice = format!("[Channel{}_Stem4]", s.from_deck);
    assert!(events.iter().all(|e| e.group != voice));
    // The deck itself stays up until its own fade, and the next song is up when the band is gone.
    assert!(
        events
            .iter()
            .filter(|e| e.group == out && e.key == "volume")
            .all(|e| e.seconds >= 32. * beat - 1e-9)
    );
    let up = events
        .iter()
        .find(|e| e.group == inc && e.key == "volume" && e.value == 1.)
        .unwrap();
    assert!((up.seconds - 16. * beat).abs() < 1e-9);
    let now = Rc::new(Cell::new(0.));
    let mut api = Fake::prepared(&s, now.clone());
    api.put(&out, "playposition", 100. / s.out_duration);
    execute(&mut api, &mut Time { now, jitter: 0. }, &s).unwrap();
    assert_eq!(api.values[&(voice, "volume".into())], 1.);
    // Without the two fields nothing about the handoff changes.
    let mut plain = voice_score();
    plain.band_out_start_beat = None;
    plain.band_out_beats = None;
    assert!(
        plain
            .compile()
            .unwrap()
            .iter()
            .all(|e| !e.group.contains("Stem"))
    );
}

#[test]
fn voice_carry_over_is_refused_when_it_would_leave_a_hole_or_has_no_parts() {
    let refused = |change: &dyn Fn(&mut Score), why: &str| {
        let mut s = voice_score();
        change(&mut s);
        let error = s.compile().unwrap_err().to_string();
        assert!(error.contains(why), "{error} / {why}");
    };
    refused(&|s| s.band_out_beats = None, "start and a length");
    refused(&|s| s.band_out_start_beat = None, "start and a length");
    refused(&|s| s.band_out_beats = Some(2.), "invalid band exit");
    refused(&|s| s.band_out_beats = Some(f64::NAN), "invalid band exit");
    refused(
        &|s| s.band_out_start_beat = Some(-33.),
        "outside the handoff",
    );
    refused(
        &|s| s.band_out_start_beat = Some(12.),
        "outside the handoff",
    );
    refused(
        &|s| s.incoming_lead_beats = 32.,
        "before the incoming starts",
    );
    // An ordinary song has no parts to take out, and a part someone moved is not ours to assume.
    for (group, key, value) in [
        ("[Channel2]", "stem_count", 0.),
        ("[Channel2_Stem1]", "volume", 0.4),
        ("[Channel2_Stem4]", "mute", 1.),
    ] {
        let s = voice_score();
        assert_eq!(s.from_deck, 2);
        let now = Rc::new(Cell::new(0.));
        let mut api = Fake::prepared(&s, now.clone());
        api.put(group, key, value);
        let error = execute(&mut api, &mut Time { now, jitter: 0. }, &s)
            .unwrap_err()
            .to_string();
        assert!(
            error.contains(&format!("unprepared {group},{key}")),
            "{error}"
        );
        assert!(api.writes.is_empty());
    }
}
