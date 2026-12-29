// ads_core.js - the network-agnostic core. Copy to src/ads/ads_core.js.
//
// Pages and adapters call this and nothing else. A network is one file behind
// this surface: a route that fills slots, or a bid source that bids into a
// route. Import exactly one route. Nothing here drops a request: one that
// arrives before the gate opens is kept on its slot and replayed, which is the
// difference between an ad that appears late and an ad that never appears.
import { log, report } from './ads_diag.js';
import { createGate } from './ads_gate.js';
import { createShow } from './ads_show.js';

export const FORMATS = [
  'display', 'infeed', 'inarticle', 'native', 'multiplex',
  'anchor', 'vignette', 'interstitial', 'rewarded',
];

export const CONFIG = {
  units: {}, // '<format>:<placement>' -> the route's own unit id
  route: {}, // what the provider reads: client, networkCode, siteId, apsAccount, houseUrl, csp
};

const state = { route: null, bids: [], slots: new Map(), recipes: new Map() };
const gate = createGate(replay);
const showPath = createShow({ state, gate, define, destroy });
export const { show, showRewarded, showInterstitial, refresh } = showPath;

export function configure(values = {}) {
  Object.assign(CONFIG.units, values.units || {});
  Object.assign(CONFIG.route, values.route || {});
}

export function useRoute(provider) {
  if (state.route && state.route !== provider) {
    throw new Error('one route only: ' + state.route.id + ' is already the route');
  }
  state.route = provider;
  // A route with no tag of its own is ready the moment it registers.
  if (provider.tagReady) gate.markReady(provider);
  return provider;
}

export function useBids(provider) {
  if (!state.bids.includes(provider)) state.bids.push(provider);
  return provider;
}

// The gate: consent from the CMP, readiness from the route, and the replay.
export function setConsent(granted) { gate.setConsent(granted); }
export function canRequestAds() { return gate.state.consent; }
export function markTagReady() { gate.markReady(state.route); }
export function markTagFailed(reason) { gate.markFailed(reason); }
export function onReady(fn) { return gate.onReady(fn); }

export function loadTag() {
  if (!state.route) throw new Error('no route: import one route file first');
  gate.markLoading();
  const loading = state.route.loadTag();
  if (state.route.tagReady) gate.markReady(state.route);
  return loading;
}

export function unitFor(format, placement) {
  const unit = CONFIG.units[format + ':' + placement];
  if (!unit) throw new Error('no ad unit for ' + format + ':' + placement + ': ask the user, do not invent one');
  return unit;
}

// Idempotent per placement. Before the gate opens it returns a queued slot, not
// null: the request is kept, not dropped.
export function define(placement, format, element, options = {}) {
  if (!state.route) throw new Error('no route: import one route file before define()');
  const live = state.slots.get(placement);
  if (live && !live.pending) return live;
  const served = state.route.formats || [];
  if (served.indexOf(format) === -1) {
    throw new Error(state.route.id + ' does not serve ' + format + ': networks.md has the formats each route has');
  }
  if (!element || !element.id) throw new Error('a slot element needs an id before define(): ' + placement);
  unitFor(format, placement); // a missing unit throws here, at the call site
  if (!gate.open()) {
    const queued = { id: state.route.id, placement, format, element, options, pending: true };
    state.slots.set(placement, queued);
    log(placement, 'queued', gate.state.consent ? 'the tag was not ready yet' : 'consent was not resolved yet');
    return queued;
  }
  const slot = state.route.define({ placement, format, element, unit: unitFor(format, placement), options });
  if (!slot) throw new Error(state.route.id + ' returned no slot for ' + placement);
  state.slots.set(placement, slot);
  state.recipes.set(placement, { format, element, options });
  log(placement, 'defined', format + ' on ' + element.id);
  return slot;
}

export function destroy(placement) {
  const slot = state.slots.get(placement);
  if (!slot) return;
  state.slots.delete(placement);
  if (slot.pending) {
    log(placement, 'destroyed', 'a queued slot was dropped before it was defined');
    return;
  }
  if (slot.destroyed) return;
  slot.destroyed = true;
  if (state.route) state.route.destroy(slot);
  log(placement, 'destroyed', slot.format);
}

export function destroyAll() { [...state.slots.keys()].forEach(destroy); }

export function diagnose() {
  return report({ route: state.route, gate: gate.state, slots: state.slots });
}

// The gate opened: promote every queued slot, then show the ones that asked.
function replay() {
  [...state.slots.values()].forEach((slot) => {
    const { placement, format, element, options, wanted } = slot;
    if (!slot.pending) {
      if (wanted && !slot.requested) showPath.request(slot);
      return;
    }
    try {
      state.slots.delete(placement);
      const live = define(placement, format, element, options);
      live.wanted = wanted;
      log(placement, 'replayed', 'the gate opened after this slot asked');
      if (wanted) showPath.request(live);
    } catch (error) {
      log(placement, 'failed', error.message);
    }
  });
}

export const adsCore = {
  configure, useRoute, useBids, setConsent, canRequestAds, markTagReady, markTagFailed, onReady,
  loadTag, define, show, showRewarded, showInterstitial, refresh, destroy, destroyAll, diagnose,
};
