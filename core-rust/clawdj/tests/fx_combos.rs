use anyhow::{Result, bail};
use clawdj::fx_combos::{Combo, Score, execute};
use clawdj::pitch_play::{Clock, Controls};
use std::{cell::Cell, collections::HashMap, rc::Rc};
fn score() -> Score {
    serde_json::from_str(include_str!("../../../tests/fixtures/fx_combo_score.json")).unwrap()
}
struct Fake {
    values: HashMap<(String, String), f64>,
    writes: Vec<(String, String, f64)>,
    now: Rc<Cell<f64>>,
    latency: f64,
    /// One-based index of a single volume write whose acknowledgement is slow.
    slow_volume_at: Option<usize>,
    volume_writes: usize,
    fail: Option<String>,
}
impl Fake {
    fn prepared(s: &Score, now: Rc<Cell<f64>>) -> Self {
        let mut f = Self {
            values: HashMap::new(),
            writes: vec![],
            now,
            latency: 0.,
            slow_volume_at: None,
            volume_writes: 0,
            fail: None,
        };
        f.put("[AutoDJ]", "enabled", 0.);
        for d in 1..=4 {
            f.put(&format!("[Channel{d}]"), "play", 0.);
        }
        let g = format!("[Channel{}]", s.deck);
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
            ("duration", s.duration_seconds),
            ("track_samplerate", s.sample_rate),
            ("bpm", s.bpm),
            ("playposition", s.cue_seconds / s.duration_seconds),
        ] {
            f.put(&g, k, v);
        }
        let (a, b) = s.loop_bounds();
        f.put(&g, "loop_start_position", a);
        f.put(&g, "loop_end_position", b);
        let u = s.unit_group();
        let e = s.slot_group();
        for (k, v) in [("enabled", 1.), ("mix", 0.), ("mix_mode", 0.)] {
            f.put(&u, k, v);
        }
        for d in 1..=4 {
            f.put(
                &u,
                &format!("group_[Channel{d}]_enable"),
                if d == s.deck { 1. } else { 0. },
            );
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
            f.put(&e, k, v);
        }
        for slot in 1..=3 {
            if slot != s.slot {
                f.put(
                    &format!("[EffectRack1_EffectUnit{}_Effect{slot}]", s.unit),
                    "enabled",
                    0.,
                );
            }
        }
        f.put(&s.filter_group(), "enabled", 1.);
        f.put(&s.filter_group(), "super1", 0.5);
        f
    }
    fn put(&mut self, g: &str, k: &str, v: f64) {
        self.values.insert((g.into(), k.into()), v);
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
        if k == "volume" {
            self.volume_writes += 1;
            if self.slow_volume_at == Some(self.volume_writes) {
                self.now.set(self.now.get() + 0.07);
            }
        }
        self.now.set(self.now.get() + self.latency);
        if self.fail.as_deref() == Some(k) {
            bail!("injected {k}");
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
    fn sleep(&mut self, s: f64) -> Result<()> {
        self.now.set(self.now.get() + s + self.jitter);
        Ok(())
    }
}
#[test]
fn compile_three_and_matched_baseline_across_tempos() {
    for bpm in [70., 90., 110., 180.] {
        for combo in [
            Combo::Baseline,
            Combo::EchoHighPass,
            Combo::SlipFilter,
            Combo::EchoFader,
        ] {
            let mut s = score();
            s.bpm = bpm;
            s.combo = combo;
            s.deliberate_cuts = true;
            let e = s.compile().unwrap();
            assert!(e.windows(2).all(|w| w[0].seconds <= w[1].seconds));
            assert!((e.last().unwrap().seconds - s.total_seconds()).abs() < 1e-8);
            assert!(e.iter().all(|e| !e.key.contains("beatjump")
                && !e.key.contains("seek")
                && !e.group.contains("Master")));
        }
    }
}
#[test]
fn echo_fractions_are_native_beats() {
    let mut s = score();
    for v in [0.25, 0.75] {
        s.echo_beats = v;
        assert!(s.compile().is_ok());
    }
    s.echo_beats = 3.;
    assert!(s.compile().is_err());
}
#[test]
fn cut_requires_explicit_local_permission() {
    let mut s = score();
    s.combo = Combo::EchoFader;
    assert!(s.compile().is_err());
    s.deliberate_cuts = true;
    assert!(s.compile().is_ok());
}
#[test]
fn invalid_boundaries_and_nonfinite_values() {
    let base = score();
    for bad in [f64::NAN, f64::INFINITY, -1., 0., 201.] {
        let mut s = base.clone();
        s.bpm = bad;
        assert!(s.compile().is_err());
    }
    let mut s = base.clone();
    s.fade_beats = 8.;
    assert!(s.compile().is_err());
    s = base.clone();
    s.source_end_seconds = s.cue_seconds + s.total_seconds();
    assert!(s.compile().is_err());
    s = base.clone();
    s.roll_size = 0.3;
    assert!(s.compile().is_err());
    s = base;
    s.volume = 0.8;
    assert!(s.compile().is_err());
}
#[test]
fn explicit_grid_offset_moves_effect_not_source_or_initial_fade() {
    let base = score();
    let mut shifted = base.clone();
    shifted.phase_offset_seconds = 0.260862;
    let first = base.compile().unwrap();
    let second = shifted.compile().unwrap();
    let start = base.fade_beats * 60. / base.bpm;
    let a: Vec<_> = first
        .iter()
        .filter(|e| e.key == "volume" && e.seconds <= start)
        .map(|e| (e.seconds, e.value))
        .collect();
    let b: Vec<_> = second
        .iter()
        .filter(|e| e.key == "volume" && e.seconds <= start)
        .map(|e| (e.seconds, e.value))
        .collect();
    assert_eq!(a, b);
    assert_eq!(base.cue_seconds, shifted.cue_seconds);
    let effect = second
        .iter()
        .find(|e| e.key == "mix" && e.value > 0.)
        .unwrap();
    assert!((effect.seconds - start - shifted.phase_offset_seconds).abs() < 1e-9);
    shifted.phase_offset_seconds = -0.1;
    assert!(shifted.compile().is_err());
}

#[test]
fn stronger_wet_is_bounded_without_changing_feedback_volume_or_timing() {
    for wet in [0.45, 0.5, 0.6, 0.7] {
        let mut s = score();
        let original = s.clone();
        s.wet = wet;
        let events = s.compile().unwrap();
        assert!(events.iter().any(|e| e.key == "mix" && e.value == wet));
        let base = original.compile().unwrap();
        let unchanged = |es: Vec<clawdj::fx_combos::Event>| {
            es.into_iter()
                .filter(|e| e.key != "mix")
                .map(|e| (e.seconds, e.group, e.key, e.value))
                .collect::<Vec<_>>()
        };
        assert_eq!(unchanged(events), unchanged(base));
        assert_eq!(s.feedback, original.feedback);
        assert_eq!(s.volume, original.volume);
        assert_eq!(s.max_late_seconds, original.max_late_seconds);
    }
    for wet in [-0.01, 0.700001, 1., f64::NAN, f64::INFINITY] {
        let mut s = score();
        s.wet = wet;
        assert!(s.compile().is_err());
    }
}
#[test]
fn unknown_json_fields_refused() {
    let mut v = serde_json::to_value(score()).unwrap();
    v["surprise"] = true.into();
    assert!(serde_json::from_value::<Score>(v).is_err());
}
#[test]
fn normal_faders_are_linear_and_gentle() {
    let mut s = score();
    s.combo = Combo::Baseline;
    let e = s.compile().unwrap();
    let volumes: Vec<_> = e.iter().filter(|e| e.key == "volume").collect();
    for w in volumes.windows(2) {
        let dt = w[1].seconds - w[0].seconds;
        if dt > 1e-10 {
            let per_beat = (w[1].value - w[0].value).abs() / dt * 60. / s.bpm;
            assert!(per_beat <= 1. / 16. + 1e-9);
        }
    }
    assert_eq!(volumes.first().unwrap().value, 0.);
    assert_eq!(volumes.last().unwrap().value, 0.);
}
#[test]
fn roll_pulses_paired_and_guard_reenabled() {
    let mut s = score();
    s.combo = Combo::SlipFilter;
    let e = s.compile().unwrap();
    let rolls: Vec<_> = e.iter().filter(|e| e.key == s.roll_key()).collect();
    assert_eq!(rolls.len(), 8);
    for pair in rolls.chunks_exact(2) {
        assert_eq!(pair[0].value, 1.);
        assert_eq!(pair[1].value, 0.);
        assert!((pair[1].seconds - pair[0].seconds - 60. / s.bpm).abs() < 1e-8);
        assert!(
            e.iter()
                .any(|e| e.seconds == pair[1].seconds && e.key == "loop_enabled" && e.value == 1.)
        );
    }
}
#[test]
fn all_modes_execute_and_stop_without_mutating_other_decks() {
    for combo in [
        Combo::Baseline,
        Combo::EchoHighPass,
        Combo::SlipFilter,
        Combo::EchoFader,
    ] {
        let mut s = score();
        s.combo = combo;
        s.deliberate_cuts = true;
        let now = Rc::new(Cell::new(0.));
        let mut f = Fake::prepared(&s, now.clone());
        let mut t = Time { now, jitter: 0. };
        execute(&mut f, &mut t, &s).unwrap();
        assert_eq!(f.get("[Channel3]", "play").unwrap(), 0.);
        assert_eq!(f.get("[Channel3]", "mute").unwrap(), 1.);
        assert!(f.writes.iter().all(|(g, _, _)| !g.contains("Channel1")
            && !g.contains("Channel2")
            && !g.contains("Channel4")));
    }
}
#[test]
fn preflight_is_zero_write_on_any_missing_or_mismatched_setting() {
    let s = score();
    let now = Rc::new(Cell::new(0.));
    let base = Fake::prepared(&s, now.clone());
    for key in base.values.keys() {
        let mut f = Fake::prepared(&s, now.clone());
        f.values.remove(key);
        let mut t = Time {
            now: now.clone(),
            jitter: 0.,
        };
        assert!(execute(&mut f, &mut t, &s).is_err(), "{key:?}");
        assert!(f.writes.is_empty());
    }
}
#[test]
fn late_sleep_aborts_without_catchup_and_stops() {
    let s = score();
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    let mut t = Time { now, jitter: 0.2 };
    assert!(execute(&mut f, &mut t, &s).is_err());
    assert!(f.writes.len() < 10);
    assert_eq!(f.writes.last().unwrap().1, "play");
}
#[test]
fn one_slow_volume_reply_does_not_abort_the_fade() {
    let s = score();
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    f.slow_volume_at = Some(8);
    let mut t = Time { now, jitter: 0. };
    execute(&mut f, &mut t, &s).unwrap();
    assert!(f.volume_writes > 8);
    assert_eq!(f.get("[Channel3]", "play").unwrap(), 0.);
}
#[test]
fn late_ack_includes_play_latency_and_stops() {
    let s = score();
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    f.latency = 0.1;
    let mut t = Time { now, jitter: 0. };
    assert!(execute(&mut f, &mut t, &s).is_err());
    assert!(!f.writes.iter().any(|(_, k, _)| k == "volume"));
    assert_eq!(f.writes.last().unwrap().1, "play");
}
#[test]
fn failed_mute_does_not_skip_stop_and_reports_error() {
    let s = score();
    let now = Rc::new(Cell::new(0.));
    let mut f = Fake::prepared(&s, now.clone());
    f.fail = Some("mute".into());
    let mut t = Time { now, jitter: 0. };
    let err = execute(&mut f, &mut t, &s).unwrap_err().to_string();
    assert!(err.contains("injected"));
    assert_eq!(f.writes.last().unwrap().1, "play");
}
