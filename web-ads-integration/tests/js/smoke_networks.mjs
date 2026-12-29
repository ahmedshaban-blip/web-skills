// The AdSense route, Ezoic, the house route, and the one-route rule.
import assert from 'node:assert/strict';
import { mkdtempSync, cpSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { install, scripts } from './stub_dom.mjs';
import { installEzoic } from './stub_gpt.mjs';

const source = new URL('../../examples/', import.meta.url);

// Every scenario gets its own copy, so its own module state: a route registers
// itself on import, and two scenarios must not share one core.
function workspace() {
  const dir = mkdtempSync(join(tmpdir(), 'ads-net-'));
  cpSync(source, dir, { recursive: true });
  writeFileSync(join(dir, 'package.json'), JSON.stringify({ type: 'module' }));
  return (name) => import(pathToFileURL(join(dir, name)).href);
}
const tick = () => new Promise((resolve) => setTimeout(resolve, 0));
const ok = (line) => console.log('ok  ' + line);
const fresh = (id) => {
  const { window, document } = install();
  const element = document.createElement('div');
  element.id = id;
  document.body.appendChild(element);
  return { window, document, element };
};

// AdSense: the core creates the unit, and one unit is pushed once.
{
  const { window, element } = fresh('ad-slot-article-end');
  const load = workspace();
  const core = await load('ads_core.js');
  await load('adsense_route.js');
  core.configure({
    units: { 'inarticle:article-end': 'AD-SLOT-FROM-PREREQUISITES' },
    route: { client: 'ADSENSE-CLIENT-FROM-PREREQUISITES' },
  });
  core.setConsent(true);
  core.loadTag();
  core.define('article-end', 'inarticle', element);
  const ins = element.children[0];
  assert.equal(ins.tagName, 'INS', 'the core did not create the unit element');
  assert.equal(ins.dataset.adSlot, 'AD-SLOT-FROM-PREREQUISITES', 'the unit id is missing from the ins');
  assert.equal(ins.dataset.adClient, 'ADSENSE-CLIENT-FROM-PREREQUISITES', 'the client is missing from the ins');
  assert.equal(ins.dataset.adFormat, 'fluid', 'an in-article unit was not made fluid');
  core.show('article-end');
  core.show('article-end');
  assert.equal(window.adsbygoogle.length, 1, 'the unit was pushed more than once');
  core.destroy('article-end');
  assert.equal(element.children.length, 0, 'destroy left the unit in the page');
  ok('AdSense: one unit element, one push, freed on destroy');
}

// Two routes in one build is two auctions on one page.
{
  const load = workspace();
  await load('ads_core.js');
  await load('adsense_route.js');
  let threw = false;
  try {
    await load('admanager_route.js');
  } catch (error) {
    threw = /one route only/.test(error.message);
  }
  assert.ok(threw, 'importing a second route did not throw');
  ok('a second route throws instead of shipping two auctions');
}

// Ezoic: their scripts in their order, their placeholder id, their showAds.
{
  const { window, document, element } = fresh('placeholder');
  const ezoic = installEzoic(window);
  const load = workspace();
  const core = await load('ads_core.js');
  await load('ezoic_route.js');
  core.configure({ units: { 'display:article-end': '910' }, route: { ezoicSiteId: 'EZ-SITE-FROM-PREREQUISITES' } });
  core.setConsent(true);
  core.loadTag();
  const sources = scripts(document);
  assert.equal(sources.length, 4, 'Ezoic needs four scripts');
  assert.ok(sources[0].includes('gatekeeperconsent.com') && sources[1].includes('gatekeeperconsent.com'), 'the privacy scripts do not load first');
  assert.ok(sources[2].includes('ezojs.com') && sources[3].includes('ezoicanalytics.com'), 'the header or analytics script is missing');
  assert.equal(document.head.children[0].getAttribute('data-cfasync'), 'false', 'the privacy script can be moved by Cloudflare');
  core.define('article-end', 'display', element);
  assert.equal(element.id, 'ezoic-pub-ad-placeholder-910', 'the placeholder id is not Ezoic\'s');
  core.show('article-end');
  assert.deepEqual(ezoic.shown, [{ id: 910, required: true }], 'showAds was not called with the placement id');
  ok('Ezoic: privacy scripts first, placeholder id, showAds by placement id');
}

// House: the site's own creative, and an empty slot when there is no fill.
{
  const { document, element } = fresh('ad-slot-article-end');
  const load = workspace();
  const core = await load('ads_core.js');
  await load('house_route.js');
  core.configure({ units: { 'display:article-end': 'article-end' }, route: { houseUrl: 'https://example.test/house' } });
  core.setConsent(true);
  let creative = { href: 'https://sponsor.test/offer', src: 'https://sponsor.test/a.png', alt: 'Sponsor' };
  globalThis.fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve(creative) });
  core.define('article-end', 'display', element);
  core.show('article-end');
  await tick();
  const link = element.children[0];
  assert.equal(link.tagName, 'A', 'the house creative is not a link');
  assert.equal(link.rel, 'sponsored noopener', 'the house creative is not labelled as sponsored');
  assert.equal(link.children[0].tagName, 'IMG', 'the house creative has no image');
  // One request per slot is the rule; asking again is refresh(), which is what
  // a house route re-runs to pick up the next creative.
  creative = {};
  core.refresh('article-end');
  await tick();
  assert.equal(element.children.length, 0, 'an unfilled house slot left markup behind');
  ok('house: renders the site\'s creative, collapses when there is no fill');
  void document;
}
console.log('smoke: adsense, ezoic, house, one route');
