//! Client for the patched Mixxx localhost control API (line-delimited JSON
//! over TCP, default port 9995) — the Rust mirror of
//! `hands/mixxx_control.py`.
//!
//! The API is a universal gateway: `get`/`set` reach ANY existing Mixxx
//! ControlObject (see docs/MIXXX_CONTROL_SURFACE.md), `subscribe` pushes
//! `{"event":"change",...}` records, `load` puts a file on a deck.
//!
//! Pushed events interleave with replies on a shared connection, so
//! request/reply calls skip them. For beat-accurate waits, open a second
//! connection dedicated to subscriptions (`BeatWaiter`).

use std::io::{BufRead, BufReader, Write};
use std::net::TcpStream;
use std::time::Duration;

use anyhow::{Context, Result, anyhow, bail};
use serde_json::{Value, json};

pub const DEFAULT_PORT: u16 = 9995;

pub fn deck_group(deck: u8) -> String {
    format!("[Channel{deck}]")
}

pub struct ControlApi {
    writer: TcpStream,
    reader: BufReader<TcpStream>,
}

impl ControlApi {
    pub fn connect(port: u16) -> Result<Self> {
        let stream = TcpStream::connect(("127.0.0.1", port))
            .with_context(|| format!("Mixxx control API not reachable on 127.0.0.1:{port}"))?;
        // Interactive control frames must not wait for Nagle coalescing. This
        // does not remove Mixxx event-loop stalls or relax musical deadlines.
        stream.set_nodelay(true)?;
        stream.set_read_timeout(Some(Duration::from_secs(10)))?;
        let reader = BufReader::new(stream.try_clone()?);
        Ok(Self {
            writer: stream,
            reader,
        })
    }

    fn read_json(&mut self) -> Result<Value> {
        let mut line = String::new();
        loop {
            line.clear();
            let n = self.reader.read_line(&mut line)?;
            if n == 0 {
                bail!("control API connection closed");
            }
            if line.trim().is_empty() {
                continue;
            }
            return serde_json::from_str(line.trim()).context("invalid JSON from control API");
        }
    }

    fn request(&mut self, payload: Value) -> Result<Value> {
        let mut bytes = serde_json::to_vec(&payload)?;
        bytes.push(b'\n');
        self.writer.write_all(&bytes)?;
        loop {
            let reply = self.read_json()?;
            // Pushed subscription events can interleave with replies.
            if reply.get("event").is_some() {
                continue;
            }
            if reply.get("ok").and_then(Value::as_bool) != Some(true) {
                let message = reply
                    .get("error")
                    .and_then(Value::as_str)
                    .unwrap_or("unknown control API error");
                bail!("control API: {message}");
            }
            return Ok(reply);
        }
    }

    /// Timed handoffs must refuse the known GUI-loop transport before writes.
    pub fn require_timing_worker(&mut self) -> Result<()> {
        let reply = self.request(json!({"op":"ping"}))?;
        anyhow::ensure!(
            reply["timing_thread"] == "dedicated",
            "Combo1 requires rebuilt Mixxx with a dedicated control worker; GUI-thread API refused"
        );
        Ok(())
    }

    /// Discover live names, not a guarantee that every returned control is writable.
    pub fn groups(&mut self) -> Result<Vec<String>> {
        let reply = self.request(json!({"op": "list"}))?;
        Ok(serde_json::from_value(reply["groups"].clone())?)
    }

    pub fn keys(&mut self, group: &str) -> Result<Vec<String>> {
        let reply = self.request(json!({"op": "list", "group": group}))?;
        Ok(serde_json::from_value(reply["keys"].clone())?)
    }

    fn require_deck_setup(&mut self) -> Result<()> {
        let ping = self.request(json!({"op": "ping"}))?;
        anyhow::ensure!(
            ping["owner_thread_deck_count"] == true,
            "Mixxx does not support owner-thread deck setup"
        );
        Ok(())
    }

    /// Grow the current session without shrinking a larger setup. Refuse an old
    /// worker before issuing a write that would create players on the wrong thread.
    pub fn ensure_decks(&mut self, count: u8) -> Result<()> {
        anyhow::ensure!((2..=4).contains(&count), "expected 2, 3 or 4 decks");
        self.require_deck_setup()?;
        if self.get("[App]", "num_decks")? < f64::from(count) {
            self.write_value("[App]", "num_decks", f64::from(count))?;
        }
        anyhow::ensure!(
            self.get("[App]", "num_decks")? >= f64::from(count),
            "requested decks unavailable"
        );
        Ok(())
    }

    /// Built-in effect manifest IDs, independent of localized names and list ordering.
    pub fn builtin_effects(&mut self) -> Result<Vec<String>> {
        let reply = self.request(json!({"op":"list_builtin_effects"}))?;
        Ok(serde_json::from_value(reply["ids"].clone())?)
    }

    pub fn select_builtin_effect(&mut self, unit: u8, slot: u8, id: &str) -> Result<()> {
        self.request(
            json!({"op":"select_builtin_effect", "unit":unit, "slot":slot, "effect_id":id}),
        )?;
        Ok(())
    }

    pub fn get(&mut self, group: &str, key: &str) -> Result<f64> {
        let reply = self.request(json!({"op": "get", "group": group, "key": key}))?;
        reply
            .get("value")
            .and_then(Value::as_f64)
            .ok_or_else(|| anyhow!("get {group},{key}: reply had no numeric value"))
    }

    pub fn set(&mut self, group: &str, key: &str, value: f64) -> Result<()> {
        if matches!(group, "[App]" | "[Master]") && key == "num_decks" {
            self.require_deck_setup()?;
        }
        self.write_value(group, key, value)
    }

    fn write_value(&mut self, group: &str, key: &str, value: f64) -> Result<()> {
        self.request(json!({"op": "set", "group": group, "key": key, "value": value}))?;
        Ok(())
    }

    pub fn load(&mut self, deck: u8, path: &str, play: bool) -> Result<()> {
        self.request(json!({"op": "load", "deck": deck, "path": path, "play": play}))?;
        Ok(())
    }

    fn subscribe(&mut self, group: &str, key: &str) -> Result<()> {
        self.request(json!({"op": "subscribe", "group": group, "key": key}))?;
        Ok(())
    }
}

/// Dedicated-connection beat listener: rising edges of `[ChannelN],beat_active`.
pub struct BeatWaiter {
    api: ControlApi,
    group: String,
    last: f64,
}

impl BeatWaiter {
    pub fn new(port: u16, deck: u8) -> Result<Self> {
        let mut api = ControlApi::connect(port)?;
        let group = deck_group(deck);
        api.subscribe(&group, "beat_active")?;
        Ok(Self {
            api,
            group,
            last: 0.0,
        })
    }

    /// Block until the deck's next beat (rising edge). Errors if the read
    /// times out — a stopped deck emits no beats.
    pub fn wait_next_beat(&mut self) -> Result<()> {
        loop {
            let event = self.api.read_json()?;
            if event.get("event").and_then(Value::as_str) != Some("change") {
                continue;
            }
            if event.get("group").and_then(Value::as_str) != Some(self.group.as_str())
                || event.get("key").and_then(Value::as_str) != Some("beat_active")
            {
                continue;
            }
            let value = event.get("value").and_then(Value::as_f64).unwrap_or(0.0);
            let rising = value > 0.5 && self.last <= 0.5;
            self.last = value;
            if rising {
                return Ok(());
            }
        }
    }

    pub fn wait_beats(&mut self, beats: u32) -> Result<()> {
        for _ in 0..beats {
            self.wait_next_beat()?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod transport_tests {
    use super::*;
    #[test]
    fn old_server_is_refused_before_any_deck_write() {
        let listener = std::net::TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let port = listener.local_addr().unwrap().port();
        let peer = std::thread::spawn(move || {
            let (mut stream, _) = listener.accept().unwrap();
            stream
                .set_read_timeout(Some(Duration::from_secs(2)))
                .unwrap();
            let mut reader = BufReader::new(stream.try_clone().unwrap());
            let mut line = String::new();
            reader.read_line(&mut line).unwrap();
            assert_eq!(serde_json::from_str::<Value>(&line).unwrap()["op"], "ping");
            stream
                .write_all(b"{\"ok\":true,\"timing_thread\":\"dedicated\"}\n")
                .unwrap();
            assert_eq!(reader.read_line(&mut line).unwrap(), 0);
        });
        let mut client = ControlApi::connect(port).unwrap();
        assert!(
            client
                .ensure_decks(4)
                .unwrap_err()
                .to_string()
                .contains("owner-thread")
        );
        drop(client);
        peer.join().unwrap();
    }

    #[test]
    fn interactive_socket_disables_nagle_without_changing_timeout() {
        let listener = std::net::TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let client = ControlApi::connect(listener.local_addr().unwrap().port()).unwrap();
        assert!(client.writer.nodelay().unwrap());
        assert_eq!(
            client.writer.read_timeout().unwrap(),
            Some(Duration::from_secs(10))
        );
    }
}
