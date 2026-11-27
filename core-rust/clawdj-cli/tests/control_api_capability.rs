//! No real Mixxx/port discovery: old runtime refusal precedes any preparation/writes.
use std::{
    io::{BufRead, BufReader, Write},
    net::TcpListener,
    process::{Command, Stdio},
    thread,
    time::Duration,
};

#[test]
fn both_live_handoff_paths_refuse_gui_thread_server_before_control_access() {
    for arm in [false, true] {
        let listener = TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let port = listener.local_addr().unwrap().port();
        let server = thread::spawn(move || {
            let (mut stream, _) = listener.accept().unwrap();
            stream
                .set_read_timeout(Some(Duration::from_secs(3)))
                .unwrap();
            let mut input = BufReader::new(stream.try_clone().unwrap());
            let mut line = String::new();
            input.read_line(&mut line).unwrap();
            let request: serde_json::Value = serde_json::from_str(&line).unwrap();
            assert_eq!(request["op"], "ping");
            writeln!(stream, "{{\"ok\":true,\"pong\":true}}").unwrap();
            line.clear();
            assert_eq!(
                input.read_line(&mut line).unwrap(),
                0,
                "no further requests allowed"
            );
        });
        let mut command = Command::new(env!("CARGO_BIN_EXE_clawdj"));
        command.args(["fx-handoff", "--live", "--port", &port.to_string()]);
        if arm {
            command.arg("--arm");
        }
        let mut child = command
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .unwrap();
        let score: serde_json::Value = serde_json::from_str(include_str!(
            "../../../tests/fixtures/fx_handoff_score.json"
        ))
        .unwrap();
        writeln!(child.stdin.as_mut().unwrap(), "{score}").unwrap();
        drop(child.stdin.take());
        let output = child.wait_with_output().unwrap();
        assert!(!output.status.success());
        assert!(output.stdout.is_empty(), "no ready/success signal");
        assert!(String::from_utf8_lossy(&output.stderr).contains("dedicated control worker"));
        server.join().unwrap();
    }
}
