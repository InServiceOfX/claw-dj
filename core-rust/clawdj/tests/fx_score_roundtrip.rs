//! Python JSON -> Rust must preserve prepared native source sample coordinates.
use clawdj::fx_combos::Score;

#[test]
fn json_keeps_python_prepared_frame_at_noninteger_source_cue() {
    // ceil(20.0456 * 44100) / 44100 as Python's shortest JSON float.
    let value: f64 = serde_json::from_str("20.045600907029478").unwrap();
    assert_eq!(value.to_bits(), 20.045600907029478_f64.to_bits());
    assert_eq!((value * 44100.).ceil() * 2., 1768022.);
    let mut score: Score =
        serde_json::from_str(include_str!("../../../tests/fixtures/fx_combo_score.json")).unwrap();
    score.cue_seconds = value;
    assert_eq!(score.loop_bounds().0, 1768022.);
}

#[test]
fn python_json_guard_fixture_survives_multiple_roundtrips() {
    let mut score: Score =
        serde_json::from_str(include_str!("../../../tests/fixtures/fx_combo_score.json")).unwrap();
    score.cue_seconds = 20.045600907029478;
    score.source_end_seconds = 60.;
    let expected = score.loop_bounds();
    for _ in 0..10 {
        score = serde_json::from_str(&serde_json::to_string(&score).unwrap()).unwrap();
        assert_eq!(score.loop_bounds(), expected);
    }
}
