// The "DJ notes from the repo" panel on Curate, without a browser or a server.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, {
    innerHTML: '', textContent: '', hidden: false, listeners: {}, attributes: {},
    addEventListener(event, callback) { this.listeners[event] = callback; },
    querySelectorAll() { return []; },
    setAttribute(name, value) { this.attributes[name] = value; },
    removeAttribute(name) { delete this.attributes[name]; },
  });
  return elements.get(id);
}
const song = (key, state, in_set, more = {}) => ({
  key, kind: 'song', label: `Artist — ${key}`, words: `Words for ${key}`, strength: 'should', by: 'Ernest', date: '2026-12-24',
  does: ['comes in at 0:14'], state, in_set, songs: [{own_settings: []}], ...more,
});
const pair = {key: 'order-1', kind: 'order', label: 'One → Two', words: 'Pair them.', strength: 'should', by: 'Ernest', date: '',
  does: ['one after the other, in this order'], state: 'added', in_set: true, songs: [], waits_for: [], followed: true};
let report = {plan: 'my-mix', behind: 0, problems: [], items: [
  song('here', 'new', true), song('elsewhere', 'new', false), song('gone', 'missing', false),
  song('<b>evil</b>', 'edited', true, {songs: [{own_settings: ['cue_seconds=20']}]}), pair,
]};
const calls = [];
const events = [];
const documentListeners = {};
const answer = (...call) => { calls.push(JSON.parse(JSON.stringify(call))); return Promise.resolve({...report, touched: ['a', 'b']}); };
const context = vm.createContext({
  document: {
    getElementById: element,
    addEventListener(name, callback) { documentListeners[name] = callback; },
    dispatchEvent(event) { events.push(event.type); },
  },
  window: {clawDjLegacy: {refreshForPlan: async () => { calls.push(['lists refreshed']); }}},
  CustomEvent: class { constructor(type) { this.type = type; } },
  client: {
    djNotes: () => answer('read'), addDjNotes: (...a) => answer('add', ...a),
    removeDjNotes: (...a) => answer('remove', ...a), followOrderNote: (...a) => answer('follow', ...a),
  },
});
vm.runInContext(fs.readFileSync('brain/web/dj_notes.js', 'utf8').replace(/^import .*;\n/gm, ''), context);
const settle = async () => { for (let i = 0; i < 6; i += 1) await new Promise(resolve => setImmediate(resolve)); };

(async () => {
  await settle();
  const list = element('dj-notes-list');
  assert.deepEqual(calls, [['read']], 'opening the page only reads');
  assert.equal(element('dj-notes-summary').textContent,
    '2 new notes for your music, 1 of them for this set. 1 more note is for songs you do not have.');
  assert.equal(element('dj-notes-add').textContent, 'Add 2 new notes');
  assert.match(element('dj-notes-hint').textContent, /1 DJ note for this set is not added yet/);
  assert.match(list.innerHTML, /<details class="dj-note-group" data-note-group="New for this set">\s*<summary>New for this set \(1\)/);
  assert.match(list.innerHTML, /Your own note wins here: cue_seconds=20/);
  assert.match(list.innerHTML, /data-note-follow="order-1" checked/);
  assert.ok(!list.innerHTML.includes('<b>evil</b>'), 'song names are escaped');
  assert.ok(!list.innerHTML.includes('Words for gone'), 'songs he does not have are only counted');

  element('dj-notes-add').listeners.click();
  await settle();
  assert.deepEqual(calls.slice(1), [['add', 'my-mix'], ['lists refreshed']]);
  assert.deepEqual(events, ['clawdj:dj-notes-changed']);
  assert.match(element('dj-notes-said').textContent, /Added 2 notes\. They count from the next Build/);

  calls.length = 0;
  list.querySelectorAll = selector => selector === 'details[open]' ? [{dataset: {noteGroup: 'New for this set'}}] : [];
  list.listeners.click({target: {dataset: {noteRemove: 'here'}}});
  await settle();
  list.listeners.change({target: {dataset: {noteFollow: 'order-1'}, checked: false}});
  await settle();
  list.listeners.click({target: {dataset: {}}});
  await settle();
  assert.deepEqual(calls.filter(call => call[0] !== 'lists refreshed'), [['remove', 'my-mix', ['here']], ['follow', 'my-mix', 'order-1', false]]);

  assert.match(list.innerHTML, /data-note-group="New for this set" open>/, 'an open group stays open');

  report = {plan: null, behind: 3, problems: ['x.toml: broken'], items: [song('here', 'added', true)]};
  documentListeners['clawdj:plan-switched']();
  await settle();
  assert.equal(element('dj-notes-add').hidden, true);
  assert.equal(element('dj-notes-summary').textContent, 'Every note for your music is added. 1 entry cannot be read.');
  assert.match(element('dj-notes-hint').textContent, /3 songs got a DJ note after this mix was built/);

  context.client.djNotes = () => Promise.reject(new Error('The music drive is not connected.'));
  element('dj-notes-check').listeners.click();
  await settle();
  assert.equal(element('dj-notes-said').textContent, 'The music drive is not connected.');
  assert.ok(!('aria-busy' in element('dj-notes-panel').attributes));
})().catch(error => { console.error(error); process.exit(1); });
