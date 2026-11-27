//! Actual child/pipe/TCP protocol against a synthetic localhost server, never Mixxx.
use serde_json::{Value, json};
use std::{
    io::{BufRead, BufReader, Write},
    net::TcpListener,
    process::{Command, Stdio},
    thread,
    time::Duration,
};

#[test]
fn arm_prepares_without_writes_and_delayed_go_aborts_without_starting_incoming() {
    let score: Value = serde_json::from_str(include_str!(
        "../../../tests/fixtures/fx_handoff_score.json"
    ))
    .unwrap();
    let listener = TcpListener::bind(("127.0.0.1", 0)).unwrap();
    let port = listener.local_addr().unwrap().port();
    let source = score.clone();
    let server = thread::spawn(move || {
        let (mut stream, _) = listener.accept().unwrap();
        stream
            .set_read_timeout(Some(Duration::from_secs(5)))
            .unwrap();
        let mut reader = BufReader::new(stream.try_clone().unwrap());
        let mut writes = vec![];
        let mut line = String::new();
        loop {
            line.clear();
            if reader.read_line(&mut line).unwrap() == 0 {
                break;
            }
            let r: Value = serde_json::from_str(&line).unwrap();
            let g = r["group"].as_str().unwrap_or("");
            let k = r["key"].as_str().unwrap_or("");
            let value = match (g, k) {
                ("[Channel2]", "play") => 1.,
                ("[Channel1]" | "[Channel2]", "track_loaded" | "volume" | "loop_enabled") => 1.,
                ("[Channel2]", "duration") => source["out_duration"].as_f64().unwrap(),
                ("[Channel1]", "duration") => source["in_duration"].as_f64().unwrap(),
                ("[Channel1]" | "[Channel2]", "track_samplerate") => 44100.,
                ("[Channel2]", "loop_end_position") => source["out_loop_end"].as_f64().unwrap(),
                ("[Channel1]", "loop_end_position") => source["in_loop_end"].as_f64().unwrap(),
                ("[Channel2]", "rate_ratio") => 1.,
                ("[Channel2]", "bpm") => 100.,
                ("[Channel2]", "playposition") => 190. / source["out_duration"].as_f64().unwrap(),
                ("[Channel1]", "playposition") => {
                    source["in_cue"].as_f64().unwrap() / source["in_duration"].as_f64().unwrap()
                }
                ("[Master]", "crossfader") => 1.,
                ("[QuickEffectRack1_[Channel2]]", "enabled") => 1.,
                ("[QuickEffectRack1_[Channel2]]", "super1") => 0.5,
                ("[EffectRack1_EffectUnit2]", "enabled" | "group_[Channel2]_enable") => 1.,
                (
                    "[EffectRack1_EffectUnit2_Effect3]",
                    "loaded" | "enabled" | "parameter4" | "button_parameter1",
                ) => 1.,
                ("[EffectRack1_EffectUnit2_Effect3]", "parameter1") => 0.75,
                ("[EffectRack1_EffectUnit2_Effect3]", "parameter2") => 0.35,
                _ => 0.,
            };
            let reply = if r["op"] == "ping" {
                json!({"ok":true,"pong":true,"timing_thread":"dedicated"})
            } else if r["op"] == "set" {
                writes.push(r);
                json!({"ok":true})
            } else {
                json!({"ok":true,"value":value})
            };
            writeln!(stream, "{reply}").unwrap();
        }
        writes
    });
    let mut child = Command::new(env!("CARGO_BIN_EXE_clawdj"))
        .args(["fx-handoff", "--live", "--arm", "--port", &port.to_string()])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    let mut input = child.stdin.take().unwrap();
    let mut output = BufReader::new(child.stdout.take().unwrap());
    writeln!(input, "{score}").unwrap();
    input.flush().unwrap();
    let mut line = String::new();
    output.read_line(&mut line).unwrap();
    assert_eq!(
        serde_json::from_str::<Value>(&line).unwrap(),
        json!({"ready":true})
    );
    writeln!(input, "{}", json!({"op":"clock"})).unwrap();
    input.flush().unwrap();
    line.clear();
    output.read_line(&mut line).unwrap();
    let clock: Value = serde_json::from_str(&line).unwrap();
    thread::sleep(Duration::from_millis(120));
    writeln!(input, "{}", json!({"epoch":clock["clock_seconds"]})).unwrap();
    input.flush().unwrap();
    drop(input);
    let outcome = child.wait_with_output().unwrap();
    assert!(!outcome.status.success());
    assert!(String::from_utf8_lossy(&outcome.stderr).contains("late handoff event"));
    let writes = server.join().unwrap();
    assert_eq!(writes.len(), 4); // Only independent mute/stop cleanup on both decks.
    assert!(
        writes
            .iter()
            .all(|r| r["key"] == "mute" || (r["key"] == "play" && r["value"] == 0.))
    );
}
