// "DJ notes from the repo" on Curate: what dj_notes/ holds for the music here,
// what is new, and which order notes this mix follows.
import * as client from './plan_client.js';

const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, character => (
  {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[character]
));
const count = (number, noun) => `${number} ${noun}${number === 1 ? '' : 's'}`;
const isNew = item => item.state === 'new' || item.state === 'changed';
const isHere = item => item.state === 'added' || item.state === 'typed';

const STRENGTH = {
  must: 'Never broken, in any mix',
  should: 'Followed unless this mix has a good reason not to',
  maybe: 'A good idea, free to use or not',
};
const GROUPS = [
  ['New for this set', item => isNew(item) && item.in_set],
  ['New, for other songs you have', item => isNew(item) && !item.in_set],
  ['Followed in this set', item => isHere(item) && item.in_set],
  ['Left the way you changed them', item => item.state === 'edited' || item.state === 'removed'],
  ['Added, for other songs you have', item => isHere(item) && !item.in_set],
];

function summary(report) {
  const fresh = report.items.filter(isNew);
  const missing = report.items.filter(item => item.state === 'missing').length;
  const parts = [];
  if (fresh.length) {
    const here = fresh.filter(item => item.in_set).length;
    parts.push(`${count(fresh.length, 'new note')} for your music, ${here} of them for this set.`);
  } else {
    parts.push('Every note for your music is added.');
  }
  if (missing) parts.push(`${count(missing, 'more note')} ${missing === 1 ? 'is' : 'are'} for songs you do not have.`);
  if (report.problems.length) parts.push(`${report.problems.length === 1 ? '1 entry' : `${report.problems.length} entries`} cannot be read.`);
  return parts.join(' ');
}

// One line beside Build, only when a Build would miss or change something.
function buildHint(report) {
  const fresh = report.items.filter(item => isNew(item) && item.in_set).length;
  if (fresh) return `${count(fresh, 'DJ note')} for this set ${fresh === 1 ? 'is' : 'are'} not added yet. Add ${fresh === 1 ? 'it' : 'them'} in 1 · Curate set.`;
  if (report.behind) return `${count(report.behind, 'song')} got a DJ note after this mix was built. Build again to follow ${report.behind === 1 ? 'it' : 'them'}.`;
  return '';
}

function renderItem(item, plan) {
  const facts = [...item.does];
  if (item.waits_for?.length) facts.push(`not in this set: ${item.waits_for.join(', ')}`);
  const own = [...new Set((item.songs || []).flatMap(song => song.own_settings))];
  const button = isNew(item) || item.state === 'removed'
    ? `<button type="button" data-note-add="${escapeHtml(item.key)}">Add</button>`
    : item.state === 'added' ? `<button type="button" data-note-remove="${escapeHtml(item.key)}">Take out</button>` : '';
  const follow = item.kind === 'order' && item.state === 'added' && item.in_set && plan
    ? `<label class="dj-note-follow"><input type="checkbox" data-note-follow="${escapeHtml(item.key)}" ${item.followed ? 'checked' : ''}> Follow in this mix</label>` : '';
  const from = [item.by, item.date].filter(Boolean).join(', ');
  return `<li class="dj-note">
    <div>
      <strong>${escapeHtml(item.label)}</strong> <span class="dj-note-tag" title="${escapeHtml(STRENGTH[item.strength])}">${escapeHtml(item.strength)}</span>
      ${item.state === 'changed' ? '<span class="dj-note-tag">changed in the repo</span>' : ''}
      ${facts.length ? `<div>${escapeHtml(facts.join(' · '))}</div>` : ''}
      <div class="ingest-detail">“${escapeHtml(item.words)}”${from ? ` ${escapeHtml(from)}` : ''}</div>
      ${own.length ? `<div class="ingest-detail">Your own note wins here: ${escapeHtml(own.join(', '))}</div>` : ''}
    </div>
    <div class="dj-note-actions">${follow}${button}</div>
  </li>`;
}

function renderGroups(report, open) {
  const groups = GROUPS.map(([title, belongs]) => [title, report.items.filter(belongs)]).filter(([, items]) => items.length);
  return groups.map(([title, items]) => `<details class="dj-note-group" data-note-group="${escapeHtml(title)}"${open.has(title) ? ' open' : ''}>
      <summary>${escapeHtml(title)} (${items.length})</summary>
      <ul>${items.map(item => renderItem(item, report.plan)).join('')}</ul>
    </details>`).join('')
    + report.problems.map(problem => `<div class="banner">Cannot use: ${escapeHtml(problem)}</div>`).join('');
}

const panel = document.getElementById('dj-notes-panel');
if (panel) {
  const at = id => document.getElementById(id);
  let plan = null;
  let latest = 0;

  function show(report) {
    plan = report.plan;
    const fresh = report.items.filter(isNew).length;
    at('dj-notes-summary').textContent = summary(report);
    at('dj-notes-add').hidden = fresh === 0;
    at('dj-notes-add').textContent = `Add ${count(fresh, 'new note')}`;
    const open = new Set([...at('dj-notes-list').querySelectorAll('details[open]')].map(group => group.dataset.noteGroup));
    at('dj-notes-list').innerHTML = renderGroups(report, open);
    at('dj-notes-hint').textContent = buildHint(report);
    at('dj-notes-hint').hidden = !buildHint(report);
  }

  async function run(work, said = '') {
    const turn = ++latest;
    panel.setAttribute('aria-busy', 'true');
    panel.querySelectorAll('button,input').forEach(control => { control.disabled = true; });
    try {
      const report = await work();
      if (turn !== latest) return; // a newer request already answered for another mix
      show(report);
      at('dj-notes-said').textContent = typeof said === 'function' ? said(report) : said;
      if (said) {
        await window.clawDjLegacy?.refreshForPlan?.();
        document.dispatchEvent(new CustomEvent('clawdj:dj-notes-changed'));
      }
    } catch (error) {
      if (turn === latest) at('dj-notes-said').textContent = error.message;
    } finally {
      if (turn === latest) {
        panel.removeAttribute('aria-busy');
        panel.querySelectorAll('button,input').forEach(control => { control.disabled = false; });
      }
    }
  }

  const refresh = () => run(client.djNotes);
  const added = report => `Added ${count(report.touched.length, 'note')}. They count from the next Build; a mix that is already built does not change.`;
  at('dj-notes-check').addEventListener('click', refresh);
  at('dj-notes-add').addEventListener('click', () => run(() => client.addDjNotes(plan), added));
  at('dj-notes-list').addEventListener('click', event => {
    const {noteAdd, noteRemove} = event.target.dataset || {};
    if (noteAdd) run(() => client.addDjNotes(plan, [noteAdd]), added);
    if (noteRemove) run(() => client.removeDjNotes(plan, [noteRemove]), 'Taken out. It stays out until you add it again.');
  });
  at('dj-notes-list').addEventListener('change', event => {
    const key = event.target.dataset?.noteFollow;
    if (key) run(() => client.followOrderNote(plan, key, event.target.checked),
      event.target.checked ? 'This mix follows that note from the next Build.' : 'This mix will not follow that note from the next Build.');
  });
  document.addEventListener('clawdj:plan-switched', refresh);
  refresh();
}
