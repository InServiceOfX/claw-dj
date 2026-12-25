"""Focused static and real-HTTP checks for frontend architecture modules 32-35."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import patch

from brain import bunch_store, library_index, plan_notes, plan_paths, plan_store
from brain.playlist_editor import make_handler


ROOT = Path(__file__).parents[1]
WEB = ROOT / "brain" / "web"
MODULES = (
    "plan_client.js",
    "plan_picker.js",
    "arrange.js",
    "transition_editor.js",
    "collection_picker.js",
    "stem_crate.js",
    "stems.js",
    "dj_notes.js",
)


class PlanFrontendStaticTest(TestCase):
    @skipUnless(shutil.which("node"), "node is not installed")
    def test_arrange_refresh_with_saved_bunch_renders_track_controls(self):
        """Execute page initialization, selection and Refresh without a browser."""
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, {
    innerHTML: '', textContent: '', listeners: {}, disabled: false,
    addEventListener(event, callback) { this.listeners[event] = callback; },
    querySelectorAll() { return []; },
  });
  return elements.get(id);
}
const checkbox = element('checkbox');
checkbox.dataset = {selectTrack: 'c'};
element('arrange-root').querySelectorAll = selector =>
  selector === 'input[data-select-track]' ? [checkbox] : [];
const snapshot = {
  slug: 'saved-plan',
  tracks: ['a', 'b', 'c'].map(track_id => ({track_id, title: `Song ${track_id}`})),
  bunches: [{bunch_id: 'run', label: 'Proven run', enabled: true,
    span: {start: 0, end: 1}, track_ids: ['a', 'b']}],
  notes: [], segments: [], rev: 'revision-123', revs: {}, stale: false,
  artifact: {version: 1},
};
let reads = 0;
const context = vm.createContext({
  document: {getElementById: element, addEventListener() {}},
  window: {addEventListener() {}},
  client: {async refreshPlan(slug) {
    assert.equal(slug, 'saved-plan'); reads++; return snapshot;
  }},
  mountPlanPicker: () => ({
    refresh: async () => ({slug: 'saved-plan'}), setSnapshotState() {},
  }),
  createTransitionEditor: () => ({close() {}}),
});
// Substitute dependencies; run the entire unchanged page body and its handlers.
const source = fs.readFileSync(process.argv[1], 'utf8').replace(/^import .*;\n/gm, '');
vm.runInContext(source, context);
setImmediate(async () => {
  const root = element('arrange-root');
  assert.match(root.innerHTML, /Song a/);
  assert.match(root.innerHTML, /Song b/);
  assert.match(root.innerHTML, /Song c/);
  assert.match(root.innerHTML, /Move up/);
  assert.match(root.innerHTML, /Move down/);
  assert.match(root.innerHTML, /Edit transition/);
  assert.equal((root.innerHTML.match(/data-transition-index=/g) || []).length, 2,
    'Transitions inside a saved bunch must remain editable');
  assert.match(root.innerHTML, /id="arrange-bunch-add"[^>]*disabled/);
  assert.match(root.innerHTML, /Add to bunch \(0\)/);
  assert.equal(reads, 1);
  checkbox.checked = true;
  checkbox.listeners.change();
  assert.equal(element('arrange-bunch-add').disabled, false);
  assert.equal(element('arrange-bunch-add').textContent, 'Add to bunch (1)');
  checkbox.checked = false;
  checkbox.listeners.change();
  assert.equal(element('arrange-bunch-add').disabled, true);
  checkbox.checked = true;
  checkbox.listeners.change();
  await element('arrange-refresh').listeners.click();
  assert.equal(reads, 2);
  assert.match(root.innerHTML, /Add to bunch \(0\)/);
  assert.match(root.innerHTML, /id="arrange-bunch-add"[^>]*disabled/);
  assert.equal(element('arrange-live').textContent, 'Refreshed 3 tracks from disk.');
  snapshot.bunches = [];
  await element('arrange-refresh').listeners.click();
  assert.match(root.innerHTML, /Song c/);
  assert.doesNotMatch(root.innerHTML, /id="arrange-bunch-add"/);
});
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(WEB / "arrange.js")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    @skipUnless(shutil.which("node"), "node is not installed")
    def test_built_blends_say_what_the_second_snare_read_heard(self):
        page = (WEB / "playlist.html").read_text()
        source = page[page.index("const BACKBEAT_LABELS"):page.index("const providerState")]
        script = r"""
const assert = require('node:assert/strict');
const esc = text => String(text);
eval(process.argv[1].replace(/const /g, 'var '));
const read = (corrected, together, apart, unsure, songs_not_measured = []) => ({corrected, together, apart, unsure, songs_not_measured});
assert.equal(backbeatTotals({backbeat: {matched: 4, unverified: 2, listener_locked: 1}}), '4 matched · 2 unverified · 1 locked');
assert.equal(backbeatTotals({backbeat: {matched: 4}, backbeat_check: read([3], [1, 2], [4], [5, 6], ['x'])}),
  'snares together on 3, 1 of them after a small move · 3 to check by ear · 1 song not measured yet');
assert.equal(backbeatTotals({backbeat: {matched: 4}, backbeat_check: read([], [], [], [1], ['x', 'y'])}), '4 matched · 0 unverified');
assert.match(backbeatBadge({status: 'matched', second_read: 'unsure'}), /b45309.*check by ear/);
assert.match(backbeatBadge({status: 'unverified', second_read: 'corrected'}), /^<span title.*snare ✓ · moved/);
assert.match(backbeatBadge({status: 'matched', second_read: 'corrected', checked: 'the incoming song is nudged +145 ms'}), /title=".* · the incoming song is nudged \+145 ms">snare ✓ · moved/);
assert.match(backbeatBadge({status: 'matched', second_read: 'apart'}), /b45309.*snares apart/);
assert.match(backbeatBadge({status: 'listener_locked', second_read: 'apart'}), /locked/);
assert.match(backbeatBadge({status: 'matched'}), /snare ✓</);
"""
        result = subprocess.run([shutil.which("node"), "-e", script, source], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    @skipUnless(shutil.which("node"), "node is not installed")
    def test_song_note_editor_behavior(self):
        result = subprocess.run([shutil.which("node"), str(ROOT / "tests/song_notes_frontend.cjs")],
                                cwd=ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_playlist_integrates_picker_above_workflow_and_arrange_hash_tab(self):
        html = (WEB / "playlist.html").read_text()
        self.assertLess(html.index('id="plan-picker"'), html.index('class="nav"'))
        self.assertIn('id="nav-arrange" data-page="arrange">3 · Arrange', html)
        self.assertIn('id="page-arrange"', html)
        self.assertIn('<script type="module" src="/web/arrange.js"></script>', html)
        self.assertNotIn("9995", html)
        self.assertNotRegex(html, r"\bport\s*:")

    def test_every_workflow_nav_button_opens_its_page_on_click(self):
        # The Stems button shipped with no click handler: its page opened only from a #stems link.
        html = (WEB / "playlist.html").read_text()
        buttons = re.findall(r'<button type="button" id="(nav-[a-z]+)"[^>]*data-page="([a-z]+)"', html)
        self.assertEqual([page for _, page in buttons], ["curate", "mix", "arrange", "stems"])
        for button, page in buttons:
            self.assertIn(f"el('{button}').addEventListener('click', () => showPage('{page}'));", html)

    def test_stems_page_has_level_ending_tempo_and_analyze_controls(self):
        html = (WEB / "playlist.html").read_text()
        for control in ('id="stem-vocal-level"', 'id="stem-vocal-level-auto"', 'id="stem-analyze"',
                        '<option value="fade_after_vocal" selected>', '<option value="play_out">',
                        '<option value="match_vocal" selected>', '<option value="match_instrumental">',
                        '<option value="compromise">'):
            self.assertIn(control, html)
        crate = (WEB / "stem_crate.js").read_text()
        self.assertIn("from '/web/stems.js'", crate)
        self.assertIn("...layerChoices(),", crate)             # one set of choices for dry run and live play
        self.assertIn("'/api/stems/analyze'", crate)
        self.assertNotIn("--vocal-bpm", crate)                 # the page never names a command-line flag

    def test_stems_page_has_one_make_stems_action_for_a_chosen_full_song(self):
        html = (WEB / "playlist.html").read_text()
        for control in ('id="stem-make"', 'id="stem-source-search"', 'id="stem-sources"', 'id="stem-source-picked"',
                        'id="stem-separation-status"'):
            self.assertIn(control, html)
        self.assertEqual(html.count('id="stem-make-button"'), 1)             # exactly one Make stems action
        self.assertIn(">Make stems</button>", html)
        self.assertIn("The original file is not changed", html)
        for wrong in ("real-time", "real time"):                              # it happens ahead of playback
            self.assertNotIn(wrong, html[html.index('id="stem-make"'):html.index('id="stem-sources"')])
        crate = (WEB / "stem_crate.js").read_text()
        self.assertIn("'/api/stems/separate'", crate)
        self.assertIn("/api/stems/sources?q=", crate)
        self.assertEqual(crate.count("method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({track_id: source.track_id})"), 1)
        for event in ("separationstart", "separationprogress", "separationcomplete"):
            self.assertIn(f"emit('{event}'", crate)
        self.assertNotIn("setInterval(() => watchSeparation", crate)          # status requests never overlap
        self.assertIn("track.source_track_id || track.track_id", crate)      # a part previews as its song

    @skipUnless(shutil.which("node"), "node is not installed")
    def test_make_stems_state_and_progress_lines(self):
        script = """
        const m = await import(process.argv[1]);
        const song = {track_id: 'a', has_stems: false, stale: false};
        const running = {running: true, track_id: 'a', label: 'A — Song', started_at: 100, expected_seconds: 80,
                         phase: 'separating', progress_lines: ['separating drums, bass, other and vocals']};
        const out = {
          missing: m.sourceState(song, null).state, running: m.sourceState(song, running).state,
          ready: m.sourceState({track_id: 'c', has_stems: true}, running).state,
          stale: m.sourceState({track_id: 'd', has_stems: false, stale: true}, null).state,
          justMade: m.sourceState(song, {running: false, completed: true, track_id: 'a'}).state,
          can: [m.canMakeStems(song, null, false), m.canMakeStems(null, null, false), m.canMakeStems(song, null, true),
                m.canMakeStems({track_id: 'b'}, running, false), m.canMakeStems({track_id: 'c', has_stems: true}, null, false),
                m.canMakeStems({track_id: 'd', stale: true}, null, false)],
          line: m.separationLine(running, 130),
          done: m.separationLine({running: false, completed: true, label: 'A — Song'}),
          failed: m.separationLine({running: false, error: 'separation failed: no uv'}),
          changed: [m.separationChanged(null, running), m.separationChanged(running, {...running, started_at: 101}),
                    m.separationChanged(running, {...running, progress_lines: [...running.progress_lines, 'writing the stem file']})],
          needs: [m.needsStems({needs_stems: true}), m.needsStems({error: 'use Make stems on the Stems page for it first'}), m.needsStems({error: 'deck 1 is playing'})],
        };
        console.log(JSON.stringify(out));
        """
        result = subprocess.run([shutil.which("node"), "--input-type=module", "-e", script,
                                 (WEB / "stems.js").as_uri()], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        self.assertEqual([out[k] for k in ("missing", "running", "ready", "stale", "justMade")],
                         ["missing", "running", "ready", "stale", "ready"])
        # Only a chosen song that still needs stems, with nothing in flight and no job running.
        self.assertEqual(out["can"], [True, False, False, False, False, True])
        self.assertEqual(out["line"], "A — Song: separating drums, bass, other and vocals (30 of about 80 s)")
        self.assertIn("now has stems", out["done"])
        self.assertIn("Stems were not made: separation failed: no uv", out["failed"])
        self.assertEqual(out["changed"], [True, False, True])                 # the clock alone is no progress
        self.assertEqual(out["needs"], [True, True, False])

    @skipUnless(shutil.which("node"), "node is not installed")
    def test_stems_controls_read_the_form_and_preview_the_tempo(self):
        script = """
        const values = {'stem-vocal-level': '', 'stem-ending': 'play_out', 'stem-tempo-mode': 'compromise'};
        globalThis.document = {getElementById: id => ({get value() { return values[id]; }, set value(v) { values[id] = v; }})};
        const kept = new Map();
        globalThis.window = {localStorage: {getItem: k => kept.has(k) ? kept.get(k) : null,
          setItem: (k, v) => kept.set(k, v), removeItem: k => kept.delete(k)}};
        const m = await import(process.argv[1]);
        const out = {blank: m.layerChoices()};
        values['stem-vocal-level'] = '-4';
        out.set = m.layerChoices();
        m.rememberLevel(out.set.vocal_level_db); values['stem-vocal-level'] = ''; m.restoreLevel();
        out.restored = values['stem-vocal-level'];
        m.rememberLevel(null); values['stem-vocal-level'] = ''; m.restoreLevel();
        out.cleared = values['stem-vocal-level'];
        out.zero = m.parseLevel('0'); out.junk = m.parseLevel('loud');
        out.far = m.tempoPreview(100.9, 93.0, 'compromise');
        out.folded = m.tempoPreview(157.0, 77.0, 'match_vocal');
        out.hint = m.tempoHint({bpm: 100.9}, {bpm: 93.0}, 'match_vocal');
        out.unknown = m.tempoHint({bpm: null}, {bpm: 93.0}, 'match_vocal');
        out.summary = m.resolvedSummary({ending: 'play_out', resolved_vocal_level_db: -4, vocal_level_source: 'explicit'});
        out.moved = m.resolvedSummary({ending: 'fade_after_vocal', tempo_mode: 'compromise', playback_bpm: 96.9, vocal_tempo_movement_percent: -4.0, bed_tempo_movement_percent: 4.2});
        out.needs = [m.needsAnalysis("the vocal's tempo is unknown"), m.needsAnalysis('decks are playing')];
        console.log(JSON.stringify(out));
        """
        result = subprocess.run([shutil.which("node"), "--input-type=module", "-e", script,
                                 (WEB / "stems.js").as_uri()], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        self.assertEqual(out["blank"], {"vocal_level_db": None, "ending": "play_out", "tempo_mode": "compromise"})
        self.assertEqual(out["set"]["vocal_level_db"], -4)
        self.assertEqual((out["restored"], out["cleared"]), ("-4", ""))
        self.assertEqual((out["zero"], out["junk"]), (0, None))          # 0 dB is a level; junk is none
        self.assertAlmostEqual(out["far"]["bpm"], 96.95, delta=0.005)     # the plain average of 100.9 and 93.0
        self.assertAlmostEqual(out["far"]["vocalPercent"], -3.9, delta=0.05)
        self.assertAlmostEqual(out["far"]["bedPercent"], 4.25, delta=0.05)
        self.assertAlmostEqual(out["folded"]["bedPercent"], 1.95, delta=0.1)   # 77 against 157 is 78.5
        self.assertIn("More than 8%", out["hint"])
        self.assertIn("analyze the pair", out["unknown"])
        self.assertIn("-4.0 dB against the instrumental (your level); instrumental plays out", out["summary"])
        self.assertIn("at a compromise tempo (96.9 BPM: vocal −4.0%, instrumental +4.2%)", out["moved"])
        self.assertEqual(out["needs"], [True, False])

    def test_stems_page_can_save_a_remix_and_lists_saved_ones(self):
        html = (WEB / "playlist.html").read_text()
        self.assertEqual(html.count('id="stem-remix-save"'), 1)               # exactly one Save this remix
        self.assertIn(">Save this remix</button>", html)
        for control in ('id="stem-remix-name"', 'id="stem-remix-status"', 'id="stem-remixes"', "Saved remixes"):
            self.assertIn(control, html)
        crate = (WEB / "stem_crate.js").read_text()
        self.assertIn("api('/api/stems/remixes')", crate)
        for action in ("play", "plan", "load", "remove"):
            self.assertIn(f'data-remix-action="{action}"', crate)
        for event in ("remixsave", "remixload", "remixremove"):
            self.assertIn(f"emit('{event}'", crate)
        self.assertIn("'remixplay' : 'remixplan'", crate)
        self.assertIn("window.confirm(", crate)                               # Remove asks first
        self.assertNotIn("plan:", crate[crate.index("async function saveRemix"):crate.index("async function rowFor")])

    @skipUnless(shutil.which("node"), "node is not installed")
    def test_saved_remix_helpers(self):
        script = """
        const m = await import(process.argv[1]);
        const remix = {remix_id: 'kept', name: 'Kept', vocal: {label: 'Raekwon — Criminology (Acappella)'},
          instrumental: {label: 'Jay-Z — 99 Problems (Instrumental)'}, playback_bpm: 99.14, vocal_level_db: 1.94,
          ending: 'fade_after_vocal', tempo_mode: 'match_instrumental', created_at: '2026-11-29T16:03:05-08:00',
          vocal_start_seconds: 0, instrumental_only_bars: 8, count_shift_beats: 0};
        const out = {
          can: [m.canSaveRemix({saveable: true}, 'Mine', false), m.canSaveRemix({saveable: true}, '  ', false),
                m.canSaveRemix({saveable: true}, 'Mine', true), m.canSaveRemix({saveable: false}, 'Mine', false),
                m.canSaveRemix({saveable: true, saved_remix: true}, 'Mine', false), m.canSaveRemix(null, 'Mine', false),
                m.canSaveRemix({saveable: true, playing: true}, 'Mine', false)],
          hints: [m.saveHint({saveable: true}), m.saveHint({playing: true, dry_run: false}), m.saveHint({phase: 'stopped by user'}),
                  m.saveHint({saved_remix: true, phase: 'finished'})],
          bodies: [m.remixRequest('save', ' Mine '), m.remixRequest('load', 'kept'), m.remixRequest('plan', 'kept'),
                   m.remixRequest('play', 'kept'), m.remixRequest('remove', 'kept')],
          line: m.remixLine(remix),
          form: m.remixFormValues(remix),
          set: m.remixFormValues({...remix, vocal_start_seconds: 30.5, instrumental_only_bars: 4, count_shift_beats: -2, ending: 'play_out', vocal_level_db: -4}),
        };
        console.log(JSON.stringify(out));
        """
        result = subprocess.run([shutil.which("node"), "--input-type=module", "-e", script,
                                 (WEB / "stems.js").as_uri()], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        self.assertEqual(out["can"], [True, False, False, False, False, False, False])
        self.assertEqual(out["hints"][0], "")
        self.assertIn("played to the end", out["hints"][1])
        self.assertIn("Plan (dry run)", out["hints"][2])
        self.assertEqual(out["hints"][3], "")
        self.assertEqual(out["bodies"], [{"action": "save", "name": "Mine"}, {"action": "load", "remix_id": "kept"},
                                         {"action": "plan", "remix_id": "kept"},
                                         {"action": "play", "remix_id": "kept", "play_now": True},
                                         {"action": "remove", "remix_id": "kept", "confirm": True}])
        self.assertEqual(out["line"], "Raekwon — Criminology (Acappella) over Jay-Z — 99 Problems (Instrumental) · 99.1 BPM · "
                                      "instrumental's tempo · vocal +1.9 dB · fade after the vocal · saved 2026-11-29")
        self.assertEqual(out["form"], {"stem-vocal-from": "", "stem-lead-bars": "8", "stem-count-shift": "0",
                                       "stem-vocal-level": "1.94", "stem-ending": "fade_after_vocal",
                                       "stem-tempo-mode": "match_instrumental"})
        self.assertEqual((out["set"]["stem-vocal-from"], out["set"]["stem-lead-bars"], out["set"]["stem-count-shift"],
                          out["set"]["stem-vocal-level"], out["set"]["stem-ending"]), ("30.5", "4", "-2", "-4", "play_out"))

    def test_module_import_graph_and_concurrency_contracts_are_present(self):
        client = (WEB / "plan_client.js").read_text()
        picker = (WEB / "plan_picker.js").read_text()
        arrange = (WEB / "arrange.js").read_text()
        editor = (WEB / "transition_editor.js").read_text()
        self.assertIn("if (!response.ok)", client)
        self.assertIn("base_rev", client)
        self.assertIn("PlanConflictError", client)
        self.assertIn("new AbortController()", client)
        self.assertIn("conflicting_bunch_id", arrange)
        self.assertIn("shared_track_ids", arrange)
        self.assertIn("library bunch", arrange.lower())
        self.assertIn("event.preventDefault()", arrange)
        self.assertIn("aria-live", arrange)
        self.assertNotIn("Element.moveBefore", arrange)
        self.assertIn("setStatus", picker)
        self.assertIn("author: 'human'", editor)
        self.assertIn("override_fields", editor)

    def test_every_referenced_web_script_exists(self):
        html = (WEB / "playlist.html").read_text()
        sources = re.findall(r'<script[^>]+src="/web/([^"/]+)"', html)
        self.assertEqual(sources, ["arrange.js", "dj_notes.js"])
        for source in sources:
            self.assertTrue((WEB / source).is_file(), source)

    @skipUnless(shutil.which("node"), "node is not installed")
    def test_browser_modules_parse_with_node_check(self):
        for module in MODULES:
            result = subprocess.run(
                [shutil.which("node"), "--check", str(WEB / module)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, f"{module}: {result.stderr}")


class PlanFrontendHttpTest(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        root = Path(self.temp.name)
        self.plans = root / "plans"
        self.db = root / "library.sqlite3"
        self.patches = [
            patch.object(plan_paths, "DEFAULT_PLANS_DIR", self.plans),
            patch.object(bunch_store, "DEFAULT_INDEX", self.db),
            patch.object(plan_notes, "DEFAULT_INDEX", self.db),
            patch.object(library_index, "DEFAULT_INDEX", self.db),
        ]
        for item in self.patches:
            item.start()
        self.plan = plan_store.create("Notorious BIG tribute mix")
        plan_store.set_active(self.plan.slug)
        app = SimpleNamespace(mix_state={"running": 0}, load_plan_control_port=lambda slug: None)
        try:
            self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app))
        except PermissionError:
            for item in reversed(self.patches):
                item.stop()
            self.temp.cleanup()
            self.skipTest("execution sandbox does not permit a loopback listener")
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.server.server_address
        self.base = f"http://{host}:{port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=2) as response:
            return response.status, response.headers, response.read()

    def test_real_editor_server_serves_html_modules_and_arrange_api(self):
        status, headers, html = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn(b"3 \xc2\xb7 Arrange", html)
        for module in MODULES:
            status, headers, body = self.get(f"/web/{module}")
            self.assertEqual(status, 200)
            self.assertEqual(headers.get_content_type(), "text/javascript")
            self.assertTrue(body)
        status, _, body = self.get("/api/plans")
        self.assertEqual(status, 200)
        plans = json.loads(body)["plans"]
        self.assertEqual(plans[0]["display_name"], "Notorious BIG tribute mix")
        status, headers, body = self.get(f"/api/plans/{self.plan.slug}/arrange")
        self.assertEqual(status, 200)
        arranged = json.loads(body)
        self.assertEqual((arranged["slug"], arranged["tracks"], arranged["segments"]), (self.plan.slug, [], []))
        self.assertEqual(headers["ETag"], f'"{arranged["rev"]}"')


if __name__ == "__main__":
    import unittest
    unittest.main()
