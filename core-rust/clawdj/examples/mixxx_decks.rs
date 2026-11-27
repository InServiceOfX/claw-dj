//! Acceptance driver for Mixxx's disposable PlayerManager test. Never defaults to a live port.
use anyhow::{Context, Result, ensure};
use clawdj::control_api::{ControlApi, deck_group};
use std::time::{Duration, Instant};

fn wait_for(mut ready: impl FnMut() -> Result<bool>, what: &str) -> Result<()> {
    let deadline = Instant::now() + Duration::from_secs(5);
    while !ready()? {
        ensure!(Instant::now() < deadline, "timed out waiting for {what}");
        std::thread::sleep(Duration::from_millis(10));
    }
    Ok(())
}

fn main() -> Result<()> {
    let port: u16 = std::env::var("MIXXX_FIXTURE_PORT")?.parse()?;
    let tracks: Vec<_> = std::env::args().skip(1).collect();
    ensure!(
        (2..=4).contains(&tracks.len()),
        "expected 2–4 fixture tracks"
    );
    let decks = tracks.len() as u8;
    let mut api = ControlApi::connect(port)?;
    api.ensure_decks(decks)?;
    let echo = "org.mixxx.effects.echo";
    ensure!(
        api.builtin_effects()?.iter().any(|id| id == echo),
        "Echo not installed"
    );
    api.select_builtin_effect(2, 3, echo)?;
    ensure!(
        api.select_builtin_effect(2, 3, "not-installed").is_err(),
        "accepted missing effect"
    );
    ensure!(
        api.select_builtin_effect(2, 0, echo).is_err(),
        "accepted invalid slot"
    );
    let groups = api.groups()?;
    let mut targets = Vec::new();
    for deck in 1..=decks {
        let group = deck_group(deck);
        let eq = format!("[EqualizerRack1_{group}_Effect1]");
        ensure!(groups.contains(&eq), "missing equalizer for {group}");
        let keys = api.keys(&eq)?;
        targets.push((group.clone(), "volume".to_owned()));
        for band in 1..=3 {
            let key = format!("parameter{band}");
            ensure!(keys.contains(&key), "missing {eq},{key}");
            targets.push((eq.clone(), key));
        }
        api.load(deck, &tracks[usize::from(deck - 1)], false)?;
        wait_for(|| Ok(api.get(&group, "duration")? > 0.0), "track load")?;
        api.set(&group, "play", 1.0)?;
        wait_for(
            || Ok(api.get(&group, "playposition")? > 0.0),
            "deck audio position to advance",
        )
        .with_context(|| group.clone())?;
    }
    let mut expected = targets
        .iter()
        .map(|(g, k)| api.get(g, k))
        .collect::<Result<Vec<_>>>()?;
    for (i, (group, key)) in targets.iter().enumerate() {
        expected[i] = 0.25 + i as f64 / 32.0;
        api.set(group, key, expected[i])?;
        for ((g, k), want) in targets.iter().zip(&expected) {
            let value = api.get(g, k)?;
            ensure!(
                (value - want).abs() < 1e-5,
                "{g},{k}: wanted {want}, got {value} after {group},{key}"
            );
        }
    }
    for value in [-1.0, 0.0, 1.0] {
        api.set("[Master]", "crossfader", value)?;
        ensure!(
            (api.get("[Master]", "crossfader")? - value).abs() < 1e-5,
            "crossfader"
        );
    }
    for deck in 1..=decks {
        api.set(&deck_group(deck), "play", 0.0)?;
        for other in 1..=decks {
            let want = if other > deck { 1.0 } else { 0.0 };
            wait_for(
                || Ok(api.get(&deck_group(other), "play")? == want),
                "independent transport",
            )?;
        }
    }
    Ok(())
}
