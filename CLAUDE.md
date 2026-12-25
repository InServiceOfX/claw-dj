# CLAUDE.md — claw-dj

Read and follow `AGENTS.md`. It is the canonical cross-agent instruction file
for Hermes, Claude Code, Codex, and other coding harnesses in this repository.

Before doing anything else in this repo, read `PROGRESS.md` (current
state, run commands, prioritized next steps — kept agent-agnostic for any
harness) and `docs/HANDOFF.md` — the deep context: it links to
`docs/HACKATHON.md` (event context) and `docs/ARCHITECTURE.md` (system
design: the brain/hands split and why). Keep both updated as you work.

Keep `docs/HANDOFF.md` updated as work progresses — especially "known gaps
/ next steps" and "what's built so far" — so it stays accurate for the next
machine/session, not just this one.

## Git

Work happens on feature branches, never directly on `main`/`master` — check
`git branch --show-current` before every commit (the checked-out branch can
change mid-session if Ernest merges to `master` himself, which he does
frequently after reviewing). If it's `master`, create or switch to a branch
first. Ernest reviews and merges to `main`/`master` himself.

## Multiple implementations of the same thing

This project absorbed a more mature prior attempt at itself (`core-rust/`,
`agent/` — see `docs/prior-research/` and `docs/HANDOFF.md`). Don't assume
the newest-written code in `hands/` is the current direction by default;
check `docs/HANDOFF.md`'s "known gaps" for which implementation is actually
live.

## Data

`brain/data/` (scanned crate, demo subsets, `.m3u` files) is gitignored on
purpose. Some files are derived from a personal media library; others contain
human DJ notes and plan edits that are not recoverable by scanning. What Ernest
hears in a song therefore belongs in `dj_notes/`, which git keeps (`AGENTS.md`,
"DJ notes"). A fresh clone or worktree does not include `brain/data/`. Follow
`docs/SETUP_NEW_MACHINE.md` for data transfer/reconstruction, preserve existing
annotations, and read the latest `PROGRESS.md` summary for required song timings.
