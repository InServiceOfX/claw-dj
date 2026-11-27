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
