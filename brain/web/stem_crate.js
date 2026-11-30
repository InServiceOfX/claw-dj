// Stems page: every vocals-only and instrumental-only track in the library.
// Scroll or search each list, preview any row in the browser (not Mixxx),
// pick one vocal and one instrumental, then plan or play the layer live in
// Mixxx. Nothing is rendered: the server runs hands.stem_layer.

import { canSaveRemix, remixFormValues, remixLine, remixRequest, saveHint } from '/web/stems.js';
import { canMakeStems, layerChoices, needsAnalysis, needsStems, parseLevel, rememberLevel, resolvedSummary, restoreLevel, separationChanged, separationLine, sourceState, tempoHint } from '/web/stems.js';

const el = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const state = { data: null, vocal: null, bed: null, beds: null, polling: null, analyzing: null, loaded: false,
  remixes: [], remixGeneration: 0, remixPosting: false, layerStatus: null, nameEdited: false,
  sources: [], source: null, separation: null, sepGeneration: 0, sepTimer: null, sepPosting: false, sepFailures: 0, sepCycle: false };

// What happens on the page is announced as events on #page-stems, for anything that contains it.
const emit = (name, detail) => el('page-stems').dispatchEvent(new CustomEvent(name, {detail, bubbles: true}));

async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.message || data.error || response.statusText);
  return data;
}

function length(seconds) {
  if (!seconds) return '—';
  const s = Math.round(seconds);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

function row(track, kind) {
  const picked = (kind === 'vocals_only' ? state.vocal : state.bed)?.track_id === track.track_id;
  const label = `${track.artist} — ${track.title}`;
  const flags = [
    track.separated ? `<span class="stem-flag" title="${kind === 'vocals_only' ? 'The vocal separated from the full song; its drums, bass and other parts are muted on the deck' : 'The full song with its vocal muted on the deck'}">${esc(track.role_label || 'separated')}</span>` : '',
    track.kind_source === 'override' ? '<span class="stem-flag">hand</span>' : '',
    track.clean ? '<span class="stem-flag">clean</span>' : '',
    track.score !== undefined ? `<span class="stem-flag" title="${esc(track.reason)}">fit ${track.score.toFixed(1)}</span>` : '',
  ].join('');
  return `<div class="stem-row${picked ? ' is-picked' : ''}" data-stem-id="${esc(track.track_id)}" data-stem-kind="${kind}">
    <button type="button" class="preview-btn" data-preview-id="${esc(track.source_track_id || track.track_id)}" data-preview-label="${esc(label)}" title="${track.separated ? 'Preview the full song in this tab (not Mixxx)' : 'Preview in this tab (not Mixxx)'}" aria-label="Preview ${esc(label)}">▶</button>
    <label class="stem-pick"><input type="radio" name="stem-${kind}" value="${esc(track.track_id)}" ${picked ? 'checked' : ''} aria-label="Use ${esc(label)}">
      <span><span class="title" title="${esc(track.title)}">${esc(track.title)}</span>${flags ? `<span class="stem-flags">${flags}</span>` : ''}<span class="artist">${esc(track.artist)}${track.album ? ' · ' + esc(track.album) : ''}</span></span></label>
    <span class="bpm ${track.bpm ? '' : 'missing'}" title="${track.bpm_source ? 'from ' + track.bpm_source : 'Mixxx analyzes on load'}">${track.bpm ? track.bpm.toFixed(1) : '—'}</span>
    <span class="key ${track.key ? '' : 'missing'}">${esc(track.key || '—')}</span>
    <span class="len">${length(track.duration_seconds)}</span>
    ${track.separated ? '<span></span>' : `<select class="stem-kind" data-kind-for="${esc(track.track_id)}" aria-label="Track type for ${esc(label)}" title="Detected from the ${esc(track.kind_source)}${track.kind_evidence ? ': ' + esc(track.kind_evidence) : ''}">
      <option value="" selected>type…</option>
      <option value="vocals_only">vocals only</option>
      <option value="instrumental_only">instrumental</option>
      <option value="full_mix">full mix</option>
      <option value="auto">auto (from name)</option>
    </select>`}
  </div>`;
}

// A full song in the Make stems search: preview it, choose it; the one Make stems button acts on the choice.
function sourceRow(source) {
  const label = `${source.artist} — ${source.title}`;
  const picked = state.source?.track_id === source.track_id;
  const stand = sourceState(source, state.separation);
  return `<div class="stem-row stem-source${picked ? ' is-picked' : ''}" data-source-id="${esc(source.track_id)}">
    <button type="button" class="preview-btn" data-preview-id="${esc(source.track_id)}" data-preview-label="${esc(label)}" title="Preview in this tab (not Mixxx)" aria-label="Preview ${esc(label)}">▶</button>
    <label class="stem-pick"><input type="radio" name="stem-source" value="${esc(source.track_id)}" ${picked ? 'checked' : ''} aria-label="Choose ${esc(label)}">
      <span><span class="title" title="${esc(source.title)}">${esc(source.title)}</span><span class="artist">${esc(source.artist)}${source.album ? ' · ' + esc(source.album) : ''}</span></span></label>
    <span class="bpm ${source.bpm ? '' : 'missing'}">${source.bpm ? source.bpm.toFixed(1) : '—'}</span>
    <span class="key ${source.key ? '' : 'missing'}">${esc(source.key || '—')}</span>
    <span class="len">${length(source.duration_seconds)}</span>
    <span class="stem-flag" data-source-state="${stand.state}">${esc(stand.label)}</span>
  </div>`;
}

function renderSources() {
  el('stem-sources').innerHTML = state.sources.map(sourceRow).join('');
  const picked = state.source;
  el('stem-source-picked').textContent = picked ? `${picked.artist} — ${picked.title}: ${sourceState(picked, state.separation).label}` : 'choose a full song';
  el('stem-make-button').disabled = !canMakeStems(picked, state.separation, state.sepPosting);
}

// Searching only reads the library: it never starts a separation, an analysis or playback.
async function searchSources() {
  const q = el('stem-source-search').value.trim();
  if (!q) { state.sources = []; renderSources(); return; }
  try {
    const result = await api(`/api/stems/sources?q=${encodeURIComponent(q)}`);
    if (el('stem-source-search').value.trim() !== q) return;      // a later search is already on its way
    state.sources = result.sources || [];
    if (state.source) state.source = state.sources.find(s => s.track_id === state.source.track_id) || state.source;
    renderSources();
    if (!state.sources.length && !state.separation?.running) el('stem-separation-status').textContent = 'No full song matches.';
  } catch (error) {
    el('stem-separation-status').textContent = `Could not search the library: ${error.message}`;
  }
}

function stopWatchingSeparation() {
  state.sepGeneration += 1;                      // late answers from an older cycle are ignored
  if (state.sepTimer) { clearTimeout(state.sepTimer); state.sepTimer = null; }
}

// Show the server's word on the one separation job; poll again only while it runs.
async function applySeparation(status, generation) {
  if (generation !== state.sepGeneration) return;
  const changed = separationChanged(state.separation, status);
  state.separation = status;
  const line = separationLine(status);
  if (line) el('stem-separation-status').textContent = line;
  renderSources();
  if (changed) emit('separationprogress', {status, progress_lines: [...(status.progress_lines || [])]});
  if (status.running) {
    state.sepCycle = true;
    state.sepTimer = setTimeout(() => watchSeparation(generation), 1000);
    return;
  }
  const finishedHere = state.sepCycle;
  state.sepCycle = false;
  if (finishedHere && status.completed && !status.error) {
    emit('separationcomplete', {track_id: status.track_id, label: status.label, record: status.record});
    // The song's vocal and instrumental are new rows: re-read both lists, keeping what was picked.
    try { await reloadKeepingPicks(); await searchSources(); } catch (_) { /* the lists can be refreshed by hand */ }
    if (generation === state.sepGeneration) el('stem-separation-status').textContent = separationLine(status);
  }
}

// One status request at a time; three failures in a row stop the watching, never the job.
async function watchSeparation(generation) {
  if (generation !== state.sepGeneration) return;
  state.sepTimer = null;
  let status;
  try {
    status = await api('/api/stems/separate');
    state.sepFailures = 0;
  } catch (error) {
    if (generation !== state.sepGeneration) return;
    state.sepFailures += 1;
    if (state.sepFailures >= 3) {
      el('stem-separation-status').textContent = 'Lost touch with the editor while the stems were being made. Reload the page to see how it went.';
      return;
    }
    state.sepTimer = setTimeout(() => watchSeparation(generation), 1000);
    return;
  }
  await applySeparation(status, generation);
}

// Only the Make stems button calls this, for the song chosen in the list.
async function makeStems() {
  const source = state.source;
  if (!canMakeStems(source, state.separation, state.sepPosting)) return;
  state.sepPosting = true;
  renderSources();
  try {
    const status = await api('/api/stems/separate', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({track_id: source.track_id})});
    stopWatchingSeparation();
    state.sepFailures = 0;
    state.sepCycle = true;
    emit('separationstart', {track_id: source.track_id, label: `${source.artist} — ${source.title}`});
    state.sepPosting = false;
    await applySeparation(status, state.sepGeneration);
  } catch (error) {
    el('stem-separation-status').textContent = error.message;
  } finally {
    state.sepPosting = false;
    renderSources();
  }
}

function render() {
  if (!state.data) return;
  const vocals = state.data.vocals_only;
  const beds = state.beds || state.data.instrumental_only;
  el('stem-vocal-count').textContent = vocals.length.toLocaleString();
  el('stem-bed-count').textContent = state.beds ? `${beds.length} best fits` : beds.length.toLocaleString();
  el('stem-vocals').innerHTML = vocals.length ? vocals.map(t => row(t, 'vocals_only')).join('') : '<div class="empty">No vocals-only tracks match.</div>';
  el('stem-beds').innerHTML = beds.length ? beds.map(t => row(t, 'instrumental_only')).join('') : '<div class="empty">No instrumentals match.</div>';
  el('stem-beds-all').hidden = !state.beds;
  renderPick();
}

function renderPick() {
  const v = state.vocal, b = state.bed;
  el('stem-picked-vocal').textContent = v ? `${v.artist} — ${v.title}` : 'choose a vocal';
  el('stem-picked-bed').textContent = b ? `${b.artist} — ${b.title}` : 'choose an instrumental';
  const ready = Boolean(v && b);
  el('stem-plan').disabled = !ready;
  el('stem-play').disabled = !ready;
  el('stem-suggest').disabled = !v;
  if (!state.analyzing) {
    el('stem-analyze').disabled = !ready;
    // A separated part takes its tempo from its song's own beats, so it needs no BPM first.
    const missing = [v, b].filter(track => track && !track.bpm && !track.separated).map(track => track.title);
    el('stem-analyze-status').textContent = missing.length ? `No BPM yet: ${missing.join('; ')}. Analyze before planning.` : '';
  }
  el('stem-tempo-hint').textContent = tempoHint(v, b, el('stem-tempo-mode').value);
}

async function load(refresh = false) {
  const q = el('stem-search').value.trim();
  el('stem-status').textContent = 'Reading the library…';
  try {
    state.data = await api(`/api/stems?q=${encodeURIComponent(q)}${refresh ? '&refresh=1' : ''}`);
    state.beds = null;
    el('stem-status').textContent = `${state.data.counts.vocals_only.toLocaleString()} vocals only · ${state.data.counts.instrumental_only.toLocaleString()} instrumentals`;
    render();
  } catch (error) {
    el('stem-status').textContent = `Could not read the library: ${error.message}`;
  }
}

// A row is looked up in its own list (a separated vocal and instrumental have ids of their own).
function find(id, kind) {
  const vocals = state.data?.vocals_only || [];
  const beds = [...(state.beds || []), ...(state.data?.instrumental_only || [])];
  const all = kind === 'vocals_only' ? vocals : kind === 'instrumental_only' ? beds : [...vocals, ...beds];
  return all.find(t => t.track_id === id) || null;
}

function options(dryRun) {
  const from = el('stem-vocal-from').value.trim();
  return {
    vocal_id: state.vocal.track_id,
    bed_id: state.bed.track_id,
    vocal_from_seconds: from === '' ? null : Number(from),
    count_shift_beats: Number(el('stem-count-shift').value),
    lead_bars: Number(el('stem-lead-bars').value),
    ...layerChoices(),
    dry_run: dryRun,
  };
}

// ---- saved remixes

const post = body => ({method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});

function remixRow(remix) {
  const id = esc(remix.remix_id), name = esc(remix.name);
  return `<div class="stem-remix" data-remix-id="${id}">
    <span><span class="title" title="${name}">${name}</span><span class="artist">${esc(remixLine(remix))}</span></span>
    <span class="stem-remix-actions">
      <button type="button" data-remix-action="play" data-remix-id="${id}" aria-label="Play ${name} in Mixxx">Play</button>
      <button type="button" data-remix-action="plan" data-remix-id="${id}" aria-label="Plan ${name} (dry run)">Plan</button>
      <button type="button" data-remix-action="load" data-remix-id="${id}" aria-label="Load ${name} into the form">Load</button>
      <button type="button" data-remix-action="remove" data-remix-id="${id}" aria-label="Remove ${name}">Remove</button>
    </span>
  </div>`;
}

function renderRemixes() {
  el('stem-remix-count').textContent = state.remixes.length ? state.remixes.length.toLocaleString() : '';
  el('stem-remixes').innerHTML = state.remixes.length ? state.remixes.map(remixRow).join('')
    : '<div class="empty">Nothing saved yet. Plan or play a pair you like, then press Save this remix.</div>';
}

// Reading the list never plans, plays or changes what can be saved.
async function loadRemixes() {
  const generation = ++state.remixGeneration;
  try {
    const result = await api('/api/stems/remixes');
    if (generation !== state.remixGeneration) return;            // a newer read is already on its way
    state.remixes = Array.isArray(result.remixes) ? result.remixes : [];
    renderRemixes();
  } catch (error) {
    if (generation === state.remixGeneration) el('stem-remix-status').textContent = `Could not read the saved remixes: ${error.message}`;
  }
}

// Save is offered from the server's word alone; the name is suggested once and then left to the user.
function renderSave() {
  const status = state.layerStatus;
  const name = el('stem-remix-name');
  if (status?.saveable && status.default_remix_name && !state.nameEdited && name.value !== status.default_remix_name) name.value = status.default_remix_name;
  el('stem-remix-save').disabled = !canSaveRemix(status, name.value, state.remixPosting);
  const hint = saveHint(status);
  if (hint) el('stem-remix-status').textContent = hint;
}

async function saveRemix() {
  const name = el('stem-remix-name').value;
  if (!canSaveRemix(state.layerStatus, name, state.remixPosting)) return;
  state.remixPosting = true;
  renderSave();
  try {
    const result = await api('/api/stems/remixes', post(remixRequest('save', name)));
    if (!result.saved?.remix_id) throw new Error('the editor did not confirm the save');
    el('stem-remix-status').textContent = `Saved as "${result.saved.name}". It is in Saved remixes below.`;
    state.nameEdited = false;
    emit('remixsave', {remix_id: result.saved.remix_id, name: result.saved.name});
    await loadRemixes();
  } catch (error) {
    el('stem-remix-status').textContent = `Not saved: ${error.message}`;
  } finally {
    state.remixPosting = false;
    renderSave();
  }
}

// A saved track that the current lists do not show is fetched by its title; one that is gone stays unpicked.
async function rowFor(side, kind) {
  if (!side?.track_id) return null;
  const here = find(side.track_id, kind);
  if (here) return here;
  const title = String(side.label || '').split(' — ').pop().replace(/\s*[\(\[][^\)\]]*[\)\]]\s*$/, '');
  try {
    const all = await api(`/api/stems?q=${encodeURIComponent(title)}`);
    return (all[kind] || []).find(t => t.track_id === side.track_id) || null;
  } catch (_) { return null; }
}

function setSelect(id, value) {
  const select = el(id);
  if (![...select.options].some(option => option.value === value || option.text === value)) select.add(new Option(value, value));
  select.value = value;
}

// Load puts the saved pair and choices back into the form. It changes nothing on disk and plays nothing.
async function loadRemix(remixId) {
  const result = await api('/api/stems/remixes', post(remixRequest('load', remixId)));
  const remix = result.remix;
  if (!remix) throw new Error('the editor did not return that remix');
  const [vocal, bed] = await Promise.all([rowFor(remix.vocal, 'vocals_only'), rowFor(remix.instrumental, 'instrumental_only')]);
  state.vocal = vocal; state.bed = bed;
  const values = remixFormValues(remix);
  for (const id of ['stem-vocal-from', 'stem-vocal-level']) el(id).value = values[id];
  for (const id of ['stem-lead-bars', 'stem-count-shift', 'stem-ending', 'stem-tempo-mode']) setSelect(id, values[id]);
  render();
  const missing = [[vocal, 'vocal', remix.vocal], [bed, 'instrumental', remix.instrumental]].filter(([row]) => !row)
    .map(([, word, side]) => `the ${word} (${side?.label || 'unknown'}) is not in the library lists now`);
  el('stem-remix-status').textContent = missing.length ? `Loaded "${remix.name}", but ${missing.join(' and ')}.`
    : `Loaded "${remix.name}" into the form. Change anything, plan or play it, then save it as a new remix.`;
  if (!missing.length) emit('remixload', {remix_id: remix.remix_id, name: remix.name});
}

async function replayRemix(action, remixId, name) {
  if (action === 'play') {
    const ok = el('stem-confirm');
    if (!ok.checked) {                                   // the same tick as any live layer; nothing is sent
      el('stem-layer-status').textContent = 'Not started: tick the highlighted "Play in Mixxx now" box, then press Play again. It starts decks 1 and 2.';
      ok.closest('label').classList.add('attention');
      ok.focus();
      return;
    }
  }
  const status = await api('/api/stems/remixes', post(remixRequest(action, remixId)));
  showLayer(status);
  if (!state.polling) state.polling = setInterval(async () => showLayer(await api('/api/stems/layer')), 1000);
  emit(action === 'play' ? 'remixplay' : 'remixplan', {remix_id: remixId, name, status});
}

async function removeRemix(remixId, name, row) {
  if (!window.confirm(`Remove the saved remix "${name}"? Only its saved file is removed; the songs are not touched.`)) return;
  const next = row.nextElementSibling || row.previousElementSibling;
  await api('/api/stems/remixes', post(remixRequest('remove', remixId)));
  el('stem-remix-status').textContent = `Removed "${name}".`;
  emit('remixremove', {remix_id: remixId});
  const nextId = next?.dataset?.remixId;
  await loadRemixes();
  const target = nextId && document.querySelector(`.stem-remix[data-remix-id="${CSS.escape(nextId)}"] button`);
  (target || el('stem-remixes-region')).focus();
}

async function remixAction(button) {
  const action = button.dataset.remixAction, remixId = button.dataset.remixId;
  const remix = state.remixes.find(r => r.remix_id === remixId);
  const name = remix?.name || remixId;
  try {
    if (action === 'load') await loadRemix(remixId);
    else if (action === 'remove') await removeRemix(remixId, name, button.closest('.stem-remix'));
    else await replayRemix(action, remixId, name);
  } catch (error) {
    el(action === 'load' || action === 'remove' ? 'stem-remix-status' : 'stem-layer-status').textContent = error.message;
    if (/not there any more/.test(error.message)) loadRemixes();
  }
}

function showLayer(status) {
  state.layerStatus = status;
  renderSave();
  const lines = status.log || [];
  el('stem-console').textContent = lines.join('\n');
  el('stem-console').hidden = !lines.length;
  el('stem-console').scrollTop = el('stem-console').scrollHeight;
  const phase = status.phase || 'idle';
  const what = (status.dry_run ? 'Plan' : 'Mixxx') + (status.saved_remix && status.remix_name ? ` (saved remix "${status.remix_name}")` : '');
  const summary = resolvedSummary(status);
  const hint = !status.analyze_action && needsAnalysis(status.error) ? ' Press "Analyze this pair", then try again.' : '';
  if (status.analyze_action) el('stem-analyze').classList.add('primary');   // the next thing to press
  if (needsStems(status)) {
    // Point at the one Make stems button. Nothing is requested and nothing starts by itself.
    el('stem-make').open = true;
    el('stem-make-button').classList.add('primary');
    el('stem-source-search').focus();
  }
  el('stem-layer-status').textContent = status.error ? `${what}: ${phase} — ${status.error}${hint}`
    : `${what}: ${phase}${summary ? ' · ' + summary : ''}`;
  el('stem-stop').hidden = !status.playing || status.dry_run;
  if (!status.playing && state.polling) { clearInterval(state.polling); state.polling = null; }
}

async function startLayer(dryRun) {
  if (!state.vocal || !state.bed) return;
  if (!dryRun) {
    const ok = el('stem-confirm');
    if (!ok.checked) {
      // Nothing has been sent yet: point at the box that is missing its tick.
      el('stem-layer-status').textContent = 'Not started: tick the highlighted "Play in Mixxx now" box, then press Play again. It starts decks 1 and 2.';
      ok.closest('label').classList.add('attention');
      ok.focus();
      return;
    }
  }
  if (el('stem-vocal-level').value.trim() !== '' && parseLevel(el('stem-vocal-level').value) === null) {
    el('stem-layer-status').textContent = 'The vocal level must be a number of dB, or blank for the planner\'s own level.';
    return;
  }
  rememberLevel(layerChoices().vocal_level_db);
  state.nameEdited = false;
  el('stem-remix-status').textContent = '';
  try {
    showLayer(await api('/api/stems/layer', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(options(dryRun))}));
    if (!state.polling) state.polling = setInterval(async () => showLayer(await api('/api/stems/layer')), 1000);
  } catch (error) {
    el('stem-layer-status').textContent = error.message;
  }
}

// After an analysis the lists are re-read; keep the same two tracks picked, with their new BPM and key.
async function reloadKeepingPicks() {
  const picked = {vocal: state.vocal?.track_id, bed: state.bed?.track_id};
  await load(true);
  for (const [slot, id] of Object.entries(picked)) {
    if (!id) continue;
    const kind = slot === 'vocal' ? 'vocals_only' : 'instrumental_only';
    const fresh = find(id, kind);
    if (fresh) state[slot] = fresh;
    else {
      // The search no longer shows it: fetch it by title so the pick is not lost.
      try {
        const all = await api(`/api/stems?q=${encodeURIComponent(state[slot].title)}`);
        state[slot] = all[kind].find(t => t.track_id === id) || state[slot];
      } catch (_) { /* keep the old row */ }
    }
  }
  render();
}

function showAnalysis(status) {
  const lines = status.progress_lines || status.log || [];
  if (status.running || status.error || lines.length) {
    el('stem-console').textContent = lines.join('\n');
    el('stem-console').hidden = !lines.length;
    el('stem-console').scrollTop = el('stem-console').scrollHeight;
  }
  if (status.running) {
    el('stem-analyze').disabled = true;
    el('stem-analyze-status').textContent = `Analyzing ${status.track_count || ''} tracks on Mixxx's muted deck… ${lines[lines.length - 1] || ''}`;
    return;
  }
  if (state.analyzing) { clearInterval(state.analyzing); state.analyzing = null; }
  if (status.error) el('stem-analyze-status').textContent = `Analysis failed: ${status.error}`;
  else if (status.completed) {
    el('stem-analyze').classList.remove('primary');
    const report = status.report || {};
    el('stem-analyze-status').textContent = `Analyzed: ${report.complete ?? 0} of ${report.track_count ?? 0} tracks have a BPM.`;
  }
}

async function startAnalysis() {
  if (!state.vocal || !state.bed) return;
  el('stem-analyze').disabled = true;
  try {
    showAnalysis(await api('/api/stems/analyze', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({vocal_id: state.vocal.track_id, bed_id: state.bed.track_id})}));
    if (state.analyzing) clearInterval(state.analyzing);
    state.analyzing = setInterval(async () => {
      const status = await api('/api/stems/analyze');
      const wasRunning = Boolean(state.analyzing);
      showAnalysis(status);
      if (wasRunning && !status.running) {
        const message = el('stem-analyze-status').textContent;
        await reloadKeepingPicks();
        el('stem-analyze-status').textContent = message;
      }
    }, 1000);
  } catch (error) {
    el('stem-analyze-status').textContent = error.message;
    el('stem-analyze').disabled = false;
  }
}

function wire() {
  let timer;
  el('stem-search').addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(() => load(), 200); });
  el('stem-refresh').addEventListener('click', () => load(true));
  el('page-stems').addEventListener('change', async event => {
    const radio = event.target.closest('input[type=radio]');
    if (radio && radio.name === 'stem-source') {
      // Choosing a full song only marks it; Make stems is a separate, explicit press.
      state.source = state.sources.find(s => s.track_id === radio.value) || null;
      renderSources();
      return;
    }
    if (radio) {
      const track = find(radio.value, radio.name.slice(5));
      if (radio.name === 'stem-vocals_only') { state.vocal = track; el('stem-vocal-from').value = ''; }
      else state.bed = track;
      document.querySelectorAll(`.stem-row[data-stem-kind="${radio.name.slice(5)}"]`).forEach(r => r.classList.toggle('is-picked', r.dataset.stemId === radio.value));
      renderPick();
      return;
    }
    const select = event.target.closest('select.stem-kind');
    if (select && select.value) {
      try {
        const result = await api('/api/stems/kind', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({track_id: select.dataset.kindFor, kind: select.value})});
        el('stem-status').textContent = `Marked as ${result.kind.replace('_', ' ')} (${result.source}).`;
        await load(true);
      } catch (error) {
        el('stem-status').textContent = error.message;
      }
    }
  });
  el('stem-suggest').addEventListener('click', async () => {
    try {
      const result = await api(`/api/stems/beds?vocal_id=${encodeURIComponent(state.vocal.track_id)}`);
      state.beds = result.beds;
      render();
    } catch (error) { el('stem-status').textContent = error.message; }
  });
  el('stem-beds-all').addEventListener('click', () => { state.beds = null; render(); });
  el('stem-analyze').addEventListener('click', startAnalysis);
  el('stem-remix-save').addEventListener('click', saveRemix);
  el('stem-remix-name').addEventListener('input', () => { state.nameEdited = true; renderSave(); });
  el('stem-remixes').addEventListener('click', event => {
    const button = event.target.closest('button[data-remix-action]');
    if (button) remixAction(button);
  });
  let sourceTimer;
  el('stem-source-search').addEventListener('input', () => { clearTimeout(sourceTimer); sourceTimer = setTimeout(searchSources, 250); });
  el('stem-make-button').addEventListener('click', () => { el('stem-make-button').classList.remove('primary'); makeStems(); });
  window.addEventListener('pagehide', stopWatchingSeparation);
  el('stem-use-position').addEventListener('click', () => {
    const audio = el('preview-audio');
    if (!state.vocal || audio.dataset.trackId !== state.vocal.track_id) {
      el('stem-layer-status').textContent = 'Preview the chosen vocal, pause where the verse starts, then use its position.';
      return;
    }
    el('stem-vocal-from').value = audio.currentTime.toFixed(1);
  });
  el('stem-confirm').addEventListener('change', event => event.target.closest('label').classList.remove('attention'));
  el('stem-vocal-level-auto').addEventListener('click', () => { el('stem-vocal-level').value = ''; rememberLevel(null); });
  el('stem-tempo-mode').addEventListener('change', renderPick);
  restoreLevel();
  el('stem-plan').addEventListener('click', () => startLayer(true));
  el('stem-play').addEventListener('click', () => startLayer(false));
  el('stem-stop').addEventListener('click', async () => showLayer(await api('/api/stems/layer/stop', {method: 'POST'})));
}

export function showStems() {
  if (!state.loaded) { state.loaded = true; wire(); load(); }
  api('/api/stems/layer').then(showLayer).catch(() => {});
  loadRemixes();
  // A separation started before the page was reloaded keeps reporting here.
  if (!state.sepTimer && !state.sepPosting) {
    stopWatchingSeparation();
    watchSeparation(state.sepGeneration);
  }
}

window.clawdjShowStems = showStems;
