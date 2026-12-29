// The Ad Manager route, the consent gate, the rewarded guard, and APS bids.
// Runs the real example files under node, against the documented API surface.
import assert from 'node:assert/strict';
import { mkdtempSync, cpSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { install } from './stub_dom.mjs';
import { installGpt, installAps } from './stub_gpt.mjs';

// The examples are copied out and marked as modules, so the smoke proves they
// do not depend on this repo's layout.
const source = new URL('../../examples/', import.meta.url);
const dir = mkdtempSync(join(tmpdir(), 'ads-smoke-'));
cpSync(source, dir, { recursive: true });
writeFileSync(join(dir, 'package.json'), JSON.stringify({ type: 'module' }));

const load = (name) => import(pathToFileURL(join(dir, name)).href);
const tick = () => new Promise((resolve) => setTimeout(resolve, 0));
const ok = (line) => console.log('ok  ' + line);

const { window, document } = install();
const gpt = installGpt(window);
const core = await load('ads_core.js');
await load('admanager_route.js');

core.configure({
  units: {
    'display:article-end': 'article-end',
    'display:in-article': 'in-article',
    'rewarded:unlock': 'unlock',
    'interstitial:break': 'break',
  },
  route: { networkCode: 'NETWORK-CODE-FROM-PREREQUISITES' },
});

const element = document.createElement('div');
element.id = 'ad-slot-article-end';
document.body.appendChild(element);

// Before consent nothing is defined and nothing is requested, and the request
// is kept rather than dropped: that is the difference between an ad that
// appears late and one that never appears.
const queued = core.define('article-end', 'display', element);
assert.equal(queued.pending, true, 'a request made before consent was dropped instead of queued');
assert.equal(core.show('article-end'), true, 'a show before consent was dropped');
assert.equal(gpt.defineSlot.length, 0, 'defineSlot ran before consent');
ok('a request made before consent is queued, not dropped');

core.setConsent(true);
assert.equal(gpt.defineSlot.length, 0, 'a slot was defined before the tag was ready');
core.loadTag();
assert.ok(document.head.children.some((child) => child.src.includes('securepubads.g.doubleclick.net')), 'the GPT tag did not load');
assert.equal(gpt.defineSlot.length, 1, 'the queued slot was not replayed when the gate opened');
assert.equal(gpt.display.length, 1, 'the queued show was not replayed when the gate opened');
ok('the route loads its own tag once, and the gate opening replays the queue');

const slot = core.define('article-end', 'display', element);
assert.equal(gpt.defineSlot.length, 1, 'defineSlot did not run');
assert.equal(gpt.defineSlot[0].div, 'ad-slot-article-end', 'defineSlot was not given the element id');
assert.equal(gpt.defineSlot[0].path, '/NETWORK-CODE-FROM-PREREQUISITES/article-end', 'the ad unit path is wrong');
assert.equal(gpt.badDiv.length, 0);
ok('defineSlot takes the element id, not the element');

const second = document.createElement('div');
second.id = 'ad-slot-in-article';
document.body.appendChild(second);
core.define('in-article', 'display', second);
assert.equal(gpt.enableServices, 1, 'enableServices ran more than once for two slots');
ok('enableServices runs once per page, not once per slot');

assert.equal(core.define('article-end', 'display', element), slot, 'a second define made a second slot');
ok('define is idempotent per placement');

core.show('article-end');
await tick();
assert.equal(gpt.display.length, 1, 'display ran twice for one slot');
assert.equal(gpt.refresh.length, 0, 'a refresh went out with no bid registered');
ok('show displays the slot and refreshes nothing when no bid is registered');

// A bid provider fetches, attaches targeting, and the route then requests.
const aps = installAps(window, 'APS-ACCOUNT-FROM-PREREQUISITES');
core.configure({ route: { apsAccount: 'APS-ACCOUNT-FROM-PREREQUISITES' } });
await load('aps_bids.js');
element.dataset.apsSizes = '300x250';
core.destroy('article-end');
core.define('article-end', 'display', element);
core.show('article-end');
await tick();
await tick();
assert.deepEqual(aps.events.slice(0, 2), ['ad/slot/define', 'ad/targeting/fetch'], 'APS was not asked for a bid');
assert.equal(aps.attached.length, 1, 'the bid was not attached as targeting');
assert.equal(aps.attached[0].adServer, 'googletag', 'the bid was attached to the wrong ad server');
assert.equal(gpt.refresh.length, 1, 'the request did not follow the bid');
ok('APS bids, attaches targeting to the GPT slot, then the route requests');

// The reward fires once, whatever the event does.
const rewardedEl = document.createElement('div');
rewardedEl.id = 'ad-slot-unlock';
document.body.appendChild(rewardedEl);
let rewards = 0;
core.define('unlock', 'rewarded', rewardedEl, { onReward: () => { rewards += 1; } });
const granted = gpt.events.rewardedSlotGranted;
assert.ok(granted && granted.length === 1, 'the granted event is not wired');
const gptSlot = gpt.defineOutOfPageSlot[0].made;
granted[0]({ slot: gptSlot });
granted[0]({ slot: gptSlot });
assert.equal(rewards, 1, 'a repeated granted event granted twice');
ok('the reward fires once, guarded');

// A page that cannot carry an interstitial gets an empty slot, not a crash.
gpt.noOutOfPage = true;
const interstitialEl = document.createElement('div');
interstitialEl.id = 'ad-slot-break';
document.body.appendChild(interstitialEl);
const empty = core.define('break', 'interstitial', interstitialEl);
assert.equal(empty.empty, true, 'a null out-of-page slot was not reported');
ok('an out-of-page format the page cannot serve is reported empty');

const destroyed = gpt.destroySlots.length;
core.destroy('article-end');
assert.equal(gpt.destroySlots.length, destroyed + 1, 'destroy did not free the slot');
ok('destroy frees the slot');
console.log('smoke: ad manager route, gate, reward, APS');
