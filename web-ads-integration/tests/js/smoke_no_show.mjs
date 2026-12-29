// Why an ad does not appear: the queue, the rebuild, the per-format method, the
// spent slot, the room check, the empty render, and the tag that never came.
import assert from 'node:assert/strict';
import { mkdtempSync, cpSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { install } from './stub_dom.mjs';
import { installGpt } from './stub_gpt.mjs';
const source = new URL('../../examples/', import.meta.url);
const ok = (line) => console.log('ok  ' + line);
// Each scenario gets its own copy: the core holds one route, one gate and one
// registry, and a scenario must not inherit another's state.
function workspace() {
  const dir = mkdtempSync(join(tmpdir(), 'ads-noshow-'));
  cpSync(source, dir, { recursive: true });
  writeFileSync(join(dir, 'package.json'), JSON.stringify({ type: 'module' }));
  return (name) => import(pathToFileURL(join(dir, name)).href);
}

async function page(id = 'ad-slot-article-end') {
  const { window, document } = install();
  const gpt = installGpt(window);
  const element = document.createElement('div');
  element.id = id;
  document.body.appendChild(element);
  const load = workspace();
  const core = await load('ads_core.js');
  await load('admanager_route.js');
  core.configure({
    units: { 'display:article-end': 'article-end', 'interstitial:break': 'break', 'rewarded:unlock': 'unlock' },
    route: { networkCode: 'NETWORK-CODE-FROM-PREREQUISITES' },
  });
  return { window, document, gpt, element, core };
}

// A1 and A3: a request before consent, or before the tag, is kept and replayed
// once. This is the fault that leaves a page with no log at all.
{
  const { window, core, gpt, element } = await page();
  const queued = core.define('article-end', 'display', element);
  assert.equal(queued.pending, true, 'define before consent was dropped instead of queued');
  assert.equal(core.show('article-end'), true, 'show before consent was refused instead of queued');
  assert.equal(gpt.defineSlot.length, 0, 'defineSlot ran before consent');
  assert.ok(window.__adsLog.length >= 2, 'a queued request wrote nothing to the log');
  core.setConsent(true);
  assert.equal(gpt.defineSlot.length, 0, 'a slot was defined before the tag was ready');
  core.loadTag();
  assert.equal(gpt.defineSlot.length, 1, 'the queued define was not replayed');
  assert.equal(gpt.display.length, 1, 'the queued show was not replayed');
  ok('A1, A3: an early request is queued, logged and replayed once');
}

// A2: the page rendered before the gate opened, so nothing rebuilds it.
{
  const { core, gpt, element } = await page();
  let built = 0;
  core.onReady(() => {
    built += 1;
    core.define('article-end', 'display', element);
    core.show('article-end');
  });
  assert.equal(built, 0, 'onReady fired before the gate opened');
  core.setConsent(true);
  core.loadTag();
  assert.equal(built, 1, 'onReady did not fire when the gate opened');
  assert.equal(gpt.display.length, 1, 'the rebuilt slot was never shown');
  ok('A2: a page that mounted first rebuilds when the gate opens');
}

// A4: a format reached through another format's method shows nothing.
{
  const { core, element } = await page();
  core.setConsent(true);
  core.loadTag();
  core.define('article-end', 'display', element);
  assert.throws(() => core.showRewarded('article-end'), /one method per format/,
    'a display slot accepted a rewarded show');
  ok('A4: one method per format, and the wrong one throws');
}

// A5: an out-of-page slot is single use, so the second ask needs a new one.
{
  const { core, gpt, element } = await page('ad-slot-break');
  core.setConsent(true);
  core.loadTag();
  core.define('break', 'interstitial', element);
  core.showInterstitial('break');
  gpt.fire('slotRenderEnded', { slot: gpt.defineOutOfPageSlot[0].made, isEmpty: false });
  assert.equal(gpt.defineOutOfPageSlot.length, 1, 'a new slot was defined before the first was spent');
  core.showInterstitial('break');
  assert.equal(gpt.defineOutOfPageSlot.length, 2, 'a spent interstitial was not rebuilt');
  assert.equal(gpt.display.length, 2, 'the rebuilt interstitial was never displayed');
  ok('A5: a spent out-of-page slot is rebuilt before the next show');
}

// A6: a destroyed queued slot never comes back, and destroy runs once.
{
  const { core, gpt, element } = await page();
  core.define('article-end', 'display', element);
  core.destroy('article-end');
  core.setConsent(true);
  core.loadTag();
  assert.equal(gpt.defineSlot.length, 0, 'a destroyed queued slot was defined anyway');
  core.define('article-end', 'display', element);
  const freed = gpt.destroySlots.length;
  core.destroy('article-end');
  core.destroy('article-end');
  assert.equal(gpt.destroySlots.length, freed + 1, 'destroy freed the same slot twice');
  ok('A6: destroy is idempotent and a destroyed queued slot stays gone');
}

// A7: the quietest failure of all, a slot nobody can see.
{
  const { core, gpt, element } = await page();
  core.setConsent(true);
  core.loadTag();
  element.box = { width: 0, height: 250 };
  core.define('article-end', 'display', element);
  assert.equal(core.show('article-end'), false, 'a slot with no width was requested');
  assert.equal(gpt.display.length, 0, 'display ran on a slot with no room');
  assert.match(core.diagnose(), /no room for the ad/, 'the report does not name the room');
  ok('A7: a slot with no room is not requested, and the report says why');
}

// A8: displayed is not filled, and only the tag can say which.
{
  const { core, gpt, element } = await page();
  core.setConsent(true);
  core.loadTag();
  core.define('article-end', 'display', element);
  core.show('article-end');
  gpt.fire('slotRenderEnded', { slot: gpt.defineSlot[0].made, isEmpty: true });
  assert.match(core.diagnose(), /empty/, 'the report does not say the slot came back empty');
  assert.match(core.diagnose(), /no ad came back/, 'the report does not say why it was empty');
  ok('A8: an empty render is reported, never assumed to be an ad');
}

// D1: a tag that never loads is a named reason, not a silence.
{
  const { core, document } = await page();
  core.loadTag();
  const tag = document.head.children.find((child) => child.src.includes('gpt.js'));
  assert.ok(tag && typeof tag.onerror === 'function', 'the tag has no failure handler');
  tag.onerror();
  assert.match(core.diagnose(), /tag failed/, 'a tag that never loaded left no reason');
  assert.match(core.diagnose(), /did not load/, 'the reason does not say what to check');
  ok('D1: a tag that never loads is named: a blocker, a DNS filter or a CSP');
}
console.log('smoke: why an ad does not appear');
