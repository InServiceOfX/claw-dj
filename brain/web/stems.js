// Stems page layer controls: how loud the vocal sits against the instrumental,
// how the layer ends, and whose tempo it runs at. A blank level leaves the
// balance to the planner; the last number used is remembered in this browser.
// Nothing here plays or renders audio: it only reads the form.

const el = id => document.getElementById(id);
const LEVEL_KEY = 'clawdj.stems.vocalLevelDb';
export const ENDINGS = ['fade_after_vocal', 'play_out'];
export const TEMPO_MODES = ['match_vocal', 'match_instrumental', 'compromise'];

// "" or junk is no level at all (null); it is never read as 0 dB.
export function parseLevel(text) {
  const trimmed = String(text ?? '').trim();
  if (trimmed === '') return null;
  const value = Number(trimmed);
  return Number.isFinite(value) ? value : null;
}

// What the form asks for; sent the same way for a dry-run plan and a live play.
export function layerChoices() {
  const ending = el('stem-ending').value;
  const tempo = el('stem-tempo-mode').value;
  return {
    vocal_level_db: parseLevel(el('stem-vocal-level').value),
    ending: ENDINGS.includes(ending) ? ending : 'fade_after_vocal',
    tempo_mode: TEMPO_MODES.includes(tempo) ? tempo : 'match_vocal',
  };
}

export function rememberLevel(level, storage = window.localStorage) {
  try {
    if (level === null) storage.removeItem(LEVEL_KEY);
    else storage.setItem(LEVEL_KEY, String(level));
  } catch (_) { /* private browsing: the level is simply not remembered */ }
}

export function restoreLevel(storage = window.localStorage) {
  try {
    const saved = parseLevel(storage.getItem(LEVEL_KEY));
    if (saved !== null && el('stem-vocal-level').value === '') el('stem-vocal-level').value = String(saved);
  } catch (_) { /* nothing remembered */ }
}

// A double-time grid (157 against 78.5) is the same tempo.
export function foldTempo(bpm, toward) {
  let value = bpm;
  while (value > toward * 1.5) value /= 2;
  while (value < toward / 1.5) value *= 2;
  return value;
}

// Where each track would be moved, from the BPMs the lists already show. The
// planner measures the real tempos; this is the same sum on rounder numbers.
export function tempoPreview(vocalBpm, bedBpm, mode) {
  if (!vocalBpm || !bedBpm) return null;
  const bed = foldTempo(bedBpm, vocalBpm);
  const target = mode === 'match_instrumental' ? bed : mode === 'compromise' ? (vocalBpm + bed) / 2 : vocalBpm;
  return {
    bpm: target,
    vocalPercent: (target / vocalBpm - 1) * 100,
    bedPercent: (target / bed - 1) * 100,
  };
}

const signed = percent => (Math.abs(percent) < 0.05 ? 'not moved' : `${percent > 0 ? '+' : '−'}${Math.abs(percent).toFixed(1)}%`);

export function tempoHint(vocal, bed, mode) {
  if (!vocal || !bed) return '';
  const preview = tempoPreview(vocal.bpm, bed.bpm, mode);
  if (!preview) return 'No BPM for one of these yet: analyze the pair to see the tempos.';
  const far = Math.max(Math.abs(preview.vocalPercent), Math.abs(preview.bedPercent)) > 8;
  return `About ${preview.bpm.toFixed(1)} BPM: vocal ${signed(preview.vocalPercent)}, instrumental ${signed(preview.bedPercent)}`
    + (far ? '. More than 8% will sound stretched, even with the pitch held.' : '.');
}

// One plain line under the buttons: the level, where it came from, and the ending.
export function resolvedSummary(status) {
  if (!status || !status.ending) return '';
  const ending = status.ending === 'play_out' ? 'instrumental plays out' : 'fade after the vocal';
  const level = typeof status.resolved_vocal_level_db === 'number'
    ? `vocal ${status.resolved_vocal_level_db > 0 ? '+' : ''}${status.resolved_vocal_level_db.toFixed(1)} dB against the instrumental `
      + (status.vocal_level_source === 'explicit' ? '(your level)' : '(calculated)')
    : 'vocal level calculated by the planner';
  const moved = typeof status.playback_bpm === 'number'
    ? ` (${status.playback_bpm.toFixed(1)} BPM: vocal ${signed(status.vocal_tempo_movement_percent || 0)}, instrumental ${signed(status.bed_tempo_movement_percent || 0)})` : '';
  const tempo = ({match_instrumental: ', matching the instrumental\'s tempo', compromise: ', at a compromise tempo'}[status.tempo_mode] || '') + (status.tempo_mode && status.tempo_mode !== 'match_vocal' ? moved : '');
  return `${level}; ${ending}${tempo}`;
}

// How one full song stands: its stems are ready, are being made now, were made from an
// older version of its file (stale), or do not exist yet. The server's word wins; a job
// seen running or just completed for this song overrides an older search result.
export function sourceState(source, status) {
  if (!source) return {state: 'missing', label: ''};
  const mine = Boolean(status && status.track_id === source.track_id);
  if (mine && status.running) return {state: 'running', label: 'making stems…'};
  if (source.has_stems || (mine && status.completed)) return {state: 'ready', label: 'stems ready'};
  if (source.stale) return {state: 'stale', label: 'stems out of date'};
  return {state: 'missing', label: 'no stems yet'};
}

// The one Make stems button: only for an explicitly chosen full song that still needs stems,
// and never while a request is on its way or a separation is running.
export function canMakeStems(source, status, posting) {
  if (!source || posting || Boolean(status && status.running)) return false;
  return sourceState(source, status).state !== 'ready';
}

// One plain line about the separation job, with how long it has run when that is known.
export function separationLine(status, now = Date.now() / 1000) {
  if (!status) return '';
  const lines = status.progress_lines || [];
  if (status.error) return `Stems were not made: ${status.error}`;
  if (status.running) {
    const elapsed = status.started_at ? Math.max(0, Math.round(now - status.started_at)) : null;
    const expected = status.expected_seconds ? ` of about ${status.expected_seconds}` : '';
    const clock = elapsed === null ? '' : ` (${elapsed}${expected} s)`;
    return `${status.label || 'This song'}: ${lines[lines.length - 1] || 'starting'}${clock}`;
  }
  if (status.completed) return `${status.label || 'The song'} now has stems: its vocal and its instrumental are in the lists below, marked separated.`;
  return '';
}

// Whether the job's status or its ordered progress lines changed (the clock alone is no change).
export function separationChanged(before, after) {
  const key = status => JSON.stringify(status ? [Boolean(status.running), status.track_id || null, status.phase || null,
    Boolean(status.completed), status.error || null, status.progress_lines || []] : null);
  return key(before) !== key(after);
}

// A refusal because a full song was picked before its stems exist, or its stems went stale.
export function needsStems(status) {
  return Boolean(status && (status.needs_stems || /Make stems|not been separated yet/i.test(String(status.error || status.detail || ''))));
}

// A planner refusal about missing analysis, said as what to do next.
export function needsAnalysis(message) {
  return /tempo is unknown|no BPM|not analy[sz]ed|Analyze the pair/i.test(String(message || ''));
}

// ---- saved remixes (pure helpers; stem_crate.js owns the requests, the list and the form)

// Save is offered only when the server holds a layer that was planned, or played to its end,
// without failing; a saved remix being replayed is already saved.
export function canSaveRemix(status, name, posting) {
  return Boolean(status && status.saveable && !status.playing && !status.saved_remix) && !posting && String(name || '').trim() !== '';
}

// Why Save is not offered, in a few plain words (empty when it is).
export function saveHint(status) {
  if (!status || status.saveable) return '';
  if (status.playing) return status.dry_run || status.saved_remix ? '' : 'You can save this once it has played to the end.';
  if (status.saved_remix) return '';
  if (status.phase === 'stopped by user') return 'Stopped before the end: press Plan (dry run) with the same choices, then save.';
  return '';
}

// The exact body of each saved-remix action; the server refuses anything else.
export function remixRequest(action, value) {
  if (action === 'save') return {action, name: String(value).trim()};
  if (action === 'play') return {action, remix_id: value, play_now: true};
  if (action === 'remove') return {action, remix_id: value, confirm: true};
  return {action, remix_id: value};
}

// One line under a saved remix's name: who over whom, and how it was set.
export function remixLine(remix) {
  if (!remix) return '';
  const label = side => String((side && side.label) || '?');
  const bpm = typeof remix.playback_bpm === 'number' ? `${remix.playback_bpm.toFixed(1)} BPM` : null;
  const level = typeof remix.vocal_level_db === 'number' ? `vocal ${remix.vocal_level_db > 0 ? '+' : ''}${remix.vocal_level_db.toFixed(1)} dB` : null;
  const ending = remix.ending === 'play_out' ? 'instrumental plays out' : 'fade after the vocal';
  const tempo = ({match_instrumental: "instrumental's tempo", compromise: 'compromise tempo'})[remix.tempo_mode] || "vocal's tempo";
  const saved = remix.created_at ? `saved ${String(remix.created_at).slice(0, 10)}` : null;
  return `${label(remix.vocal)} over ${label(remix.instrumental)} · ${[bpm, tempo, level, ending, saved].filter(Boolean).join(' · ')}`;
}

// The form values a saved remix puts back (strings, as the controls hold them).
export function remixFormValues(remix) {
  return {
    'stem-vocal-from': remix.vocal_start_seconds ? String(remix.vocal_start_seconds) : '',
    'stem-lead-bars': String(remix.instrumental_only_bars ?? 8),
    'stem-count-shift': String(remix.count_shift_beats ?? 0),
    'stem-vocal-level': typeof remix.vocal_level_db === 'number' ? String(remix.vocal_level_db) : '',
    'stem-ending': remix.ending || 'fade_after_vocal',
    'stem-tempo-mode': remix.tempo_mode || 'match_vocal',
  };
}

