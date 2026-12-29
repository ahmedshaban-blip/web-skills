// ads_core.js - the route-agnostic core. Copy to src/ads/ads_core.js.
//
// Pages and framework adapters call this and nothing else. No page touches a
// vendor global directly.
//
// Fill CONFIG from the interview. An empty value throws, so a placeholder
// cannot ship by accident.

export const ROUTE = 'adsense'; // 'adsense' | 'adManager'

export const CONFIG = {
  client: '',      // AdSense client from prerequisites: 'ca-pub-' plus the user's digits.
  networkCode: '', // Ad Manager network code from prerequisites, no leading slash.
  units: {},       // '<format>:<placement>' -> ad unit id (AdSense) or path (Ad Manager)
};

const ADSENSE_TAG = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js';
const GPT_TAG = 'https://securepubads.g.doubleclick.net/tag/js/gpt.js';

const state = { tagLoaded: false, consent: false, slots: new Map() };

function unitFor(format, placement) {
  const key = format + ':' + placement;
  const unit = CONFIG.units[key];
  if (!unit) throw new Error('no ad unit for ' + key + ': ask the user, do not invent one');
  return unit;
}

function gpt() {
  window.googletag = window.googletag || { cmd: [] };
  return window.googletag;
}

export function configure(values) {
  Object.assign(CONFIG, values);
  if (ROUTE === 'adsense' && !CONFIG.client) throw new Error('no AdSense client');
  if (ROUTE === 'adManager' && !CONFIG.networkCode) throw new Error('no network code');
}

// The only gate. Called from the consent platform's callback.
export function setConsent(granted) {
  state.consent = Boolean(granted);
}

export function canRequestAds() {
  return state.consent;
}

// The framework that owns the script element tells the core it is there, so the
// loader below never creates a second one.
export function markTagReady() {
  state.tagLoaded = true;
}

// One loader for the whole site. A second call is a no-op, not a second tag.
export function loadTag() {
  if (state.tagLoaded) return;
  state.tagLoaded = true;
  const src = ROUTE === 'adsense' ? ADSENSE_TAG : GPT_TAG;
  const params = ROUTE === 'adsense' ? '?client=' + CONFIG.client : '';
  const tag = document.createElement('script');
  tag.async = true;
  tag.src = src + params;
  tag.crossOrigin = 'anonymous';
  document.head.appendChild(tag);
}

// Registers one slot on one element. Idempotent per placement: a live slot is
// returned instead of a second slot on the same element.
export function define(placement, format, element, options = {}) {
  if (!canRequestAds()) return null;
  const live = state.slots.get(placement);
  if (live) return live;
  const unit = unitFor(format, placement);

  if (ROUTE === 'adsense') {
    const slot = { placement, format, element, unit, route: 'adsense' };
    state.slots.set(placement, slot);
    return slot;
  }

  const gt = gpt();
  gt.cmd.push(() => {
    const path = '/' + CONFIG.networkCode + '/' + unit;
    let slot;
    if (format === 'interstitial' || format === 'rewarded') {
      slot = gt.defineOutOfPageSlot(path, gt.enums.OutOfPageFormat[format.toUpperCase()]);
      if (slot && options.onReward) {
        gt.pubads().addEventListener('rewardedSlotGranted', (event) => {
          if (event.slot === slot) options.onReward();
        });
      }
    } else {
      slot = gt.defineSlot(path, options.sizes || 'fluid', element);
    }
    if (!slot) return; // the page does not support this format
    slot.addService(gt.pubads());
    gt.enableServices();
    state.slots.set(placement, { placement, format, element, unit, gptSlot: slot });
  });
  return { placement, format, element, unit, queued: true };
}

// Renders an in-page slot, or shows an out-of-page one. Returns whether the
// page should wait for it: false means the caller runs its action now.
export function show(placement) {
  if (!canRequestAds()) return false;
  const slot = state.slots.get(placement);
  if (!slot) return false;

  if (slot.route === 'adsense') {
    window.adsbygoogle = window.adsbygoogle || [];
    window.adsbygoogle.push({});
    return true;
  }

  const gt = gpt();
  gt.cmd.push(() => gt.display(slot.element || slot.gptSlot));
  return true;
}

// Frees the slot and its element. Called on unmount and on a route change.
export function destroy(placement) {
  const slot = state.slots.get(placement);
  if (!slot) return;
  state.slots.delete(placement);
  if (slot.route === 'adsense' || !slot.gptSlot) return;
  const gt = gpt();
  gt.cmd.push(() => gt.destroySlots([slot.gptSlot]));
}

export function destroyAll() {
  [...state.slots.keys()].forEach(destroy);
}

// Only inside the user's cap, and never faster than Google's own floor.
export function refresh(placement) {
  const slot = state.slots.get(placement);
  if (!slot || !slot.gptSlot || !canRequestAds()) return false;
  const gt = gpt();
  gt.cmd.push(() => gt.pubads().refresh([slot.gptSlot]));
  return true;
}

export const adsCore = {
  configure, setConsent, canRequestAds, markTagReady, loadTag,
  define, show, destroy, destroyAll, refresh,
};
