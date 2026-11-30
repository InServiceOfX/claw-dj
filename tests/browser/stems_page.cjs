// Run with Playwright available on NODE_PATH. All network requests are mocked;
// synthetic songs only: nothing reaches Mixxx, the library or a real server.
// Covers the Stems page controls added 2026-11-29: the nav button, vocal level,
// ending, tempo match, the "Play in Mixxx now" tick, Analyze this pair, and
// Make stems (a full song split into a separated vocal and instrumental).
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const web = path.join(path.resolve(__dirname, '../..'), 'brain/web');
const vocal = {track_id:'synthetic-vocal',artist:'North Avenue',title:'After Hours (Acapella)',album:'Single',bpm:null,key:null,duration_seconds:200,kind:'vocals_only',kind_source:'title'};
const bed = {track_id:'synthetic-bed',artist:'Velvet Room',title:'First Light (Instrumental)',album:'Single',bpm:null,key:null,duration_seconds:240,kind:'instrumental_only',kind_source:'title'};
const errors = [], posts = [];
let layer = {playing:false,phase:'idle',log:[]};
let analysis = {running:false,phase:'idle',log:[],progress_lines:[],completed:false,error:null};
let analysisPolls = 0;
const song = {track_id:'synthetic-song',path:'synthetic-song',artist:'Harbor Lights',title:'Slow Tide',album:'LP',bpm:88.0,key:'Am',duration_seconds:260,has_stems:false,stale:false,status:'missing'};
let separation = {running:false,track_id:null,phase:'idle',progress:null,progress_lines:[],completed:false,record:null,error:null};
let separationPolls = 0;
const events = [];
let remixes = [];
const savedRecord = (id, name) => ({remix_id:id,name,path:`${id}.json`,created_at:'2026-11-29T16:03:05-08:00',vocal:{track_id:'synthetic-vocal',label:'North Avenue — After Hours (Acapella)'},instrumental:{track_id:'synthetic-bed',label:'Velvet Room — First Light (Instrumental)'},vocal_start_seconds:12.5,instrumental_only_bars:4,count_shift_beats:2,ending:'play_out',tempo_mode:'compromise',vocal_level_db:-4,playback_bpm:96.9});
const part = (role, kind) => ({...song,track_id:`separated:${role}:0123456789abcdef:synthetic-song`,source_track_id:'synthetic-song',kind,kind_source:'separated',separated:true,separated_role:role,role_label:`separated ${role}`});
const separatedRows = kind => song.has_stems ? [kind === 'vocals_only' ? part('vocal', kind) : part('instrumental', kind)] : [];

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CLAWDJ_TEST_CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless:true});
  try {
    const page = await (await browser.newContext({viewport:{width:1440,height:1100}})).newPage();
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', async route => {
      const request = route.request(), url = new URL(request.url());
      const body = request.method() === 'POST' ? request.postDataJSON() : null;
      if (body) posts.push({path:url.pathname, body});
      if (url.pathname === '/') return route.fulfill({contentType:'text/html',body:fs.readFileSync(path.join(web,'playlist.html'),'utf8')});
      if (url.pathname.startsWith('/web/')) return route.fulfill({contentType:path.extname(url.pathname) === '.css' ? 'text/css' : 'text/javascript',body:fs.readFileSync(path.join(web,path.basename(url.pathname)),'utf8')});
      let data = {};
      switch (url.pathname) {
        case '/api/meta': data={track_count:2,analyzed_count:0,selected_analyzed_count:0,selected_count:0,artists:[]}; break;
        case '/api/tracks': data={total:0,tracks:[]}; break;
        case '/api/brain': data={results:{},running:0}; break;
        case '/api/mix': data={profile:'dj-showcase',building:0,running:0,enriching:0,finalized:{count:0,tracks:[]}}; break;
        case '/api/providers': data={providers:[]}; break;
        case '/api/plans': data={plans:[]}; break;
        case '/api/collections': data={collections:[],active:null}; break;
        case '/api/stems': data={counts:{vocals_only:1,instrumental_only:1},vocals_only:[vocal,...separatedRows('vocals_only')],instrumental_only:[bed,...separatedRows('instrumental_only')]}; break;
        case '/api/stems/sources': data={sources:url.searchParams.get('q').includes('tide') ? [song] : []}; break;
        case '/api/stems/separate':
          if (body) { separation = {running:true,phase:'separating',progress:0.05,track_id:body.track_id,label:'Harbor Lights — Slow Tide',expected_seconds:80,started_at:Date.now()/1000,progress_lines:['making stems','separating drums, bass, other and vocals'],completed:false,record:null,error:null}; separationPolls = 0; }
          else if (separation.running && ++separationPolls >= 2) {
            song.has_stems = true; song.status = 'ready';
            separation = {...separation,running:false,phase:'finished',progress:1,completed:true,record:{stem_file:'/stems/slow-tide.stem.mp4'},progress_lines:[...separation.progress_lines,'stems made: /stems/slow-tide.stem.mp4']};
          }
          data = separation; break;
        case '/api/stems/remixes':
          if (!body) { data = {remixes}; break; }
          if (body.action === 'save') {
            const taken = remixes.some(r => r.name === body.name);
            const record = savedRecord(taken ? 'after-hours-2' : 'after-hours', taken ? `${body.name} 2` : body.name);
            remixes = [record, ...remixes]; data = {saved: record};
          } else if (body.action === 'load') data = {remix: remixes.find(r => r.remix_id === body.remix_id)};
          else if (body.action === 'remove') { remixes = remixes.filter(r => r.remix_id !== body.remix_id); data = {removed: body.remix_id}; }
          else { layer = {playing:false,phase:'finished',dry_run:body.action === 'plan',saved_remix:true,saveable:false,remix_name:'After Hours over First Light',log:['saved remix:  After Hours over First Light'],ending:'play_out',tempo_mode:'compromise',resolved_vocal_level_db:-4,vocal_level_source:'explicit'}; data = layer; }
          break;
        case '/api/stems/layer':
          if (body && body.dry_run && vocal.bpm) { layer = {playing:false,phase:'finished',dry_run:true,saveable:true,saved_remix:false,default_remix_name:'After Hours over First Light',log:['dry-run: no Mixxx connection'],ending:body.ending,tempo_mode:body.tempo_mode,resolved_vocal_level_db:body.vocal_level_db ?? 1.9,vocal_level_source:body.vocal_level_db === null ? 'calculated' : 'explicit'}; data = layer; break; }
          if (body) layer = body.dry_run
            ? {playing:false,phase:'failed',dry_run:true,log:['[layer] error: tempo unknown'],needs_analysis:true,analyze_action:'/api/stems/analyze',
               error:'The tempo of one of these tracks is not known yet because it has not been analyzed. Press Analyze this pair, wait for it to finish, then plan or play again.'}
            : {playing:true,phase:'vocal',dry_run:false,log:['[layer] phase: vocal'],ending:body.ending,tempo_mode:body.tempo_mode,resolved_vocal_level_db:body.vocal_level_db,vocal_level_source:'explicit'};
          data = layer; break;
        case '/api/stems/analyze':
          if (body) { analysis = {running:true,phase:'analyzing',track_count:3,log:['analyzing 3 tracks'],progress_lines:['analyzing 3 tracks'],completed:false,error:null}; analysisPolls = 0; }
          else if (analysis.running && ++analysisPolls >= 2) {
            vocal.bpm = 100.9; vocal.key = 'Dm'; bed.bpm = 93.0; bed.key = 'Ebm';
            analysis = {running:false,phase:'finished',log:['analyzing 3 tracks','analysis finished: 3 of 3 tracks have a BPM'],progress_lines:['analyzing 3 tracks','analysis finished: 3 of 3 tracks have a BPM'],completed:true,error:null,report:{track_count:3,complete:3}};
          }
          data = analysis; break;
      }
      await route.fulfill({contentType:'application/json',body:JSON.stringify(data)});
    });
    await page.goto('http://clawdj.test/#curate');
    await page.waitForFunction(() => window.clawdjShowStems);
    assert.equal(await page.locator('#page-stems').isHidden(), true);
    await page.locator('#nav-stems').click();                       // had no click handler before 2026-11-29
    await page.waitForSelector('#stem-vocals .stem-row');
    assert.equal(await page.locator('#page-stems').isHidden(), false);
    assert.equal(await page.locator('#stem-analyze').isDisabled(), true);
    await page.locator('#stem-vocals input[type=radio]').check();
    assert.equal(await page.locator('#stem-analyze').isDisabled(), true);       // the pair, never one of the two
    await page.locator('#stem-beds input[type=radio]').check();
    assert.equal(await page.locator('#stem-analyze').isDisabled(), false);
    assert((await page.locator('#stem-analyze-status').textContent()).includes('No BPM yet'));
    assert((await page.locator('#stem-tempo-hint').textContent()).includes('analyze the pair'));

    // A plan that fails for want of a tempo points at the button, in plain words.
    await page.locator('#stem-plan').click();
    await page.waitForFunction(() => document.querySelector('#stem-layer-status').textContent.includes('Press Analyze this pair'));
    assert(!(await page.locator('#stem-layer-status').textContent()).includes('--'));
    assert((await page.locator('#stem-analyze').getAttribute('class') || '').includes('primary'));

    // Analyze: one request for the pair, progress while it runs, then BPM and key in the rows.
    await page.locator('#stem-analyze').click();
    await page.waitForFunction(() => document.querySelector('#stem-analyze-status').textContent.includes('Analyzing'));
    await page.waitForFunction(() => document.querySelector('#stem-analyze-status').textContent.includes('3 of 3 tracks have a BPM'), null, {timeout: 15000});
    await page.waitForFunction(() => document.querySelector('#stem-vocals .bpm').textContent === '100.9');
    assert.deepEqual(posts.filter(p => p.path === '/api/stems/analyze').map(p => p.body), [{vocal_id:'synthetic-vocal',bed_id:'synthetic-bed'}]);
    assert.equal(await page.locator('#stem-vocals input[type=radio]').isChecked(), true);    // the picks survive the reload
    assert((await page.locator('#stem-picked-bed').textContent()).includes('First Light'));

    // Tempo: three choices, with where each track is moved.
    assert((await page.locator('#stem-tempo-hint').textContent()).includes('About 100.9 BPM'));
    assert((await page.locator('#stem-tempo-hint').textContent()).includes('More than 8%'));
    await page.locator('#stem-tempo-mode').selectOption('compromise');
    assert((await page.locator('#stem-tempo-hint').textContent()).includes('About 97.0 BPM'));
    assert(!(await page.locator('#stem-tempo-hint').textContent()).includes('More than 8%'));

    // Play without the tick: nothing is sent, and the box is pointed at.
    await page.locator('#stem-vocal-level').fill('-4');
    await page.locator('#stem-ending').selectOption('play_out');
    const before = posts.filter(p => p.path === '/api/stems/layer').length;
    await page.locator('#stem-play').click();
    assert.equal(posts.filter(p => p.path === '/api/stems/layer').length, before);
    assert((await page.locator('#stem-layer-status').textContent()).includes('Not started'));
    assert((await page.locator('#stem-confirm').evaluate(box => box.closest('label').className)).includes('attention'));
    await page.locator('#stem-confirm').check();
    assert(!(await page.locator('#stem-confirm').evaluate(box => box.closest('label').className)).includes('attention'));
    await page.locator('#stem-play').click();
    await page.waitForFunction(() => document.querySelector('#stem-layer-status').textContent.includes('instrumental plays out'));
    const sent = posts.filter(p => p.path === '/api/stems/layer').pop().body;
    assert.equal(sent.dry_run, false);
    assert.equal(sent.vocal_level_db, -4);
    assert.equal(sent.ending, 'play_out');
    assert.equal(sent.tempo_mode, 'compromise');
    assert((await page.locator('#stem-layer-status').textContent()).includes('-4.0 dB against the instrumental (your level)'));

    // The level is remembered; Auto clears it and sends null, never 0.
    assert.equal(await page.evaluate(() => localStorage.getItem('clawdj.stems.vocalLevelDb')), '-4');
    await page.locator('#stem-vocal-level-auto').click();
    assert.equal(await page.evaluate(() => localStorage.getItem('clawdj.stems.vocalLevelDb')), null);
    await page.locator('#stem-plan').click();
    await page.waitForFunction(() => document.querySelector('#stem-layer-status').textContent.startsWith('Plan'));
    assert.equal(posts.filter(p => p.path === '/api/stems/layer').pop().body.vocal_level_db, null);

    // Save this remix: offered only once a plan has succeeded; the server's copy is saved, never a client plan.
    await page.evaluate(() => { window.__remixEvents = []; for (const name of ['remixsave','remixload','remixremove','remixplan','remixplay']) document.querySelector('#page-stems').addEventListener(name, e => window.__remixEvents.push([name, e.detail.remix_id])); });
    await page.waitForFunction(() => !document.querySelector('#stem-remix-save').disabled);    // the Auto plan above succeeded
    assert.equal(await page.locator('#stem-remix-name').inputValue(), 'After Hours over First Light');
    assert((await page.locator('#stem-remixes').textContent()).includes('Nothing saved yet'));
    await page.locator('#stem-remix-save').click();
    await page.waitForSelector('#stem-remixes .stem-remix[data-remix-id="after-hours"]');
    assert.deepEqual(posts.filter(p => p.path === '/api/stems/remixes').pop().body, {action:'save',name:'After Hours over First Light'});
    assert((await page.locator('#stem-remix-status').textContent()).includes('Saved as "After Hours over First Light"'));
    await page.locator('#stem-remix-save').click();                                           // the same name again: a number, no overwrite
    await page.waitForSelector('#stem-remixes .stem-remix[data-remix-id="after-hours-2"]');
    assert.equal(await page.locator('#stem-remixes .stem-remix').count(), 2);
    assert((await page.locator('#stem-remixes .stem-remix').first().textContent()).includes('After Hours over First Light 2'));

    // Load puts the saved pair and choices back into the form; nothing plays.
    await page.locator('#stem-vocal-level').fill('');
    await page.locator('#stem-ending').selectOption('fade_after_vocal');
    const layerPosts = posts.filter(p => p.path === '/api/stems/layer').length;
    await page.locator('.stem-remix[data-remix-id="after-hours"] button[data-remix-action="load"]').click();
    await page.waitForFunction(() => document.querySelector('#stem-remix-status').textContent.includes('Loaded "After Hours over First Light"'));
    assert.equal(await page.locator('#stem-vocal-level').inputValue(), '-4');
    assert.equal(await page.locator('#stem-vocal-from').inputValue(), '12.5');
    assert.equal(await page.locator('#stem-lead-bars').inputValue(), '4');
    assert.equal(await page.locator('#stem-count-shift').inputValue(), '2');
    assert.equal(await page.locator('#stem-ending').inputValue(), 'play_out');
    assert.equal(await page.locator('#stem-tempo-mode').inputValue(), 'compromise');
    assert((await page.locator('#stem-picked-vocal').textContent()).includes('After Hours'));
    assert.equal(posts.filter(p => p.path === '/api/stems/layer').length, layerPosts);        // loading planned and played nothing

    // Play a saved remix: the same tick as any layer; without it nothing is sent.
    await page.locator('#stem-confirm').uncheck();
    const remixPosts = posts.filter(p => p.path === '/api/stems/remixes').length;
    await page.locator('.stem-remix[data-remix-id="after-hours"] button[data-remix-action="play"]').click();
    assert.equal(posts.filter(p => p.path === '/api/stems/remixes').length, remixPosts);
    assert((await page.locator('#stem-layer-status').textContent()).includes('Not started'));
    await page.locator('#stem-confirm').check();
    await page.locator('.stem-remix[data-remix-id="after-hours"] button[data-remix-action="play"]').click();
    await page.waitForFunction(() => document.querySelector('#stem-layer-status').textContent.includes('saved remix "After Hours over First Light"'));
    assert.deepEqual(posts.filter(p => p.path === '/api/stems/remixes').pop().body, {action:'play',remix_id:'after-hours',play_now:true});
    assert.equal(await page.locator('#stem-remix-save').isDisabled(), true);                  // a replay is already saved
    await page.locator('.stem-remix[data-remix-id="after-hours"] button[data-remix-action="plan"]').click();
    await page.waitForFunction(() => document.querySelector('#stem-layer-status').textContent.startsWith('Plan (saved remix'));
    assert.deepEqual(posts.filter(p => p.path === '/api/stems/remixes').pop().body, {action:'plan',remix_id:'after-hours'});

    // Remove asks first; declining removes nothing.
    page.once('dialog', dialog => dialog.dismiss());
    await page.locator('.stem-remix[data-remix-id="after-hours-2"] button[data-remix-action="remove"]').click();
    assert.equal(await page.locator('#stem-remixes .stem-remix').count(), 2);
    page.once('dialog', dialog => { assert(dialog.message().includes('Only its saved file is removed')); dialog.accept(); });
    await page.locator('.stem-remix[data-remix-id="after-hours-2"] button[data-remix-action="remove"]').click();
    await page.waitForFunction(() => document.querySelectorAll('#stem-remixes .stem-remix').length === 1);
    assert.deepEqual(posts.filter(p => p.path === '/api/stems/remixes').pop().body, {action:'remove',remix_id:'after-hours-2',confirm:true});
    const remixEvents = await page.evaluate(() => window.__remixEvents);
    assert.deepEqual(remixEvents.map(e => e[0]), ['remixsave','remixsave','remixload','remixplay','remixplan','remixremove']);

    // Make stems: find a full song, choose it, press the one button; its two parts join the lists.
    await page.evaluate(() => { window.__stemEvents = []; for (const name of ['separationstart','separationprogress','separationcomplete']) document.querySelector('#page-stems').addEventListener(name, e => window.__stemEvents.push([name, e.detail.track_id || (e.detail.status && e.detail.status.phase)])); });
    await page.locator('#stem-make summary').click();
    assert.equal(await page.locator('#stem-make-button').count(), 1);
    assert.equal(await page.locator('#stem-make-button').isDisabled(), true);            // nothing is chosen yet
    await page.locator('#stem-source-search').fill('slow tide');
    await page.waitForSelector('#stem-sources .stem-source');
    assert.equal(posts.filter(p => p.path === '/api/stems/separate').length, 0);          // searching starts nothing
    assert.equal(await page.locator('#stem-make-button').isDisabled(), true);
    assert((await page.locator('#stem-sources .stem-source').textContent()).includes('no stems yet'));
    await page.locator('#stem-sources input[type=radio]').check();
    assert.equal(posts.filter(p => p.path === '/api/stems/separate').length, 0);          // choosing starts nothing
    assert((await page.locator('#stem-source-picked').textContent()).includes('Slow Tide'));
    assert.equal(await page.locator('#stem-make-button').isDisabled(), false);
    await page.locator('#stem-make-button').click();
    await page.waitForFunction(() => document.querySelector('#stem-separation-status').textContent.includes('separating drums, bass, other and vocals'));
    assert.equal(await page.locator('#stem-make-button').isDisabled(), true);             // one job at a time
    assert((await page.locator('#stem-sources .stem-source').textContent()).includes('making stems'));
    await page.waitForFunction(() => document.querySelector('#stem-separation-status').textContent.includes('now has stems'), null, {timeout: 15000});
    assert.deepEqual(posts.filter(p => p.path === '/api/stems/separate').map(p => p.body), [{track_id:'synthetic-song'}]);
    await page.waitForSelector('#stem-vocals .stem-row[data-stem-id^="separated:vocal:"]');
    await page.waitForSelector('#stem-beds .stem-row[data-stem-id^="separated:instrumental:"]');
    assert((await page.locator('#stem-vocals .stem-row[data-stem-id^="separated:vocal:"]').textContent()).includes('separated vocal'));
    assert.equal(await page.locator('#stem-vocals .stem-row[data-stem-id^="separated:"] select').count(), 0);   // no type override on a part
    assert.equal(await page.locator('#stem-vocals .stem-row[data-stem-id^="separated:"] .preview-btn').getAttribute('data-preview-id'), 'synthetic-song');
    assert.equal(await page.locator('#stem-make-button').isDisabled(), true);             // its stems are ready
    const seen = await page.evaluate(() => window.__stemEvents);
    assert.deepEqual(seen.filter(e => e[0] === 'separationstart'), [['separationstart', 'synthetic-song']]);
    assert.equal(seen.filter(e => e[0] === 'separationcomplete').length, 1);              // exactly once
    assert(seen.some(e => e[0] === 'separationprogress'));
    // The separated vocal over the studio instrumental: the part's own id goes as the vocal.
    await page.locator('#stem-vocals .stem-row[data-stem-id^="separated:vocal:"] input[type=radio]').check();
    assert((await page.locator('#stem-picked-vocal').textContent()).includes('Slow Tide'));
    assert((await page.locator('#stem-picked-bed').textContent()).includes('First Light'));       // the instrumental pick is untouched
    await page.locator('#stem-plan').click();
    await page.waitForFunction(() => document.querySelector('#stem-layer-status').textContent.startsWith('Plan'));
    const separatedPlan = posts.filter(p => p.path === '/api/stems/layer').pop().body;
    assert.equal(separatedPlan.vocal_id, 'separated:vocal:0123456789abcdef:synthetic-song');
    assert.equal(separatedPlan.bed_id, 'synthetic-bed');
    assert.deepEqual(errors, []);
    console.log('stems page: all checks passed');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error('FAILED:', error.message, errors); process.exit(1); });
