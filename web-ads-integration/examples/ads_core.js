// ads_core.js - the network-agnostic core. Copy to src/ads/ads_core.js.
//
// Pages and framework adapters call this and nothing else: no page and no
// framework adapter touches a network global.
//
// A network is one provider file behind this surface. A provider that fills a
// slot is a route (adsense_route.js, admanager_route.js, ezoic_route.js,
// house_route.js). A provider that bids into a route instead of filling it is
// registered with useBids (aps_bids.js). Import exactly one route: two routes
// in one build is two auctions on one page, and the second import throws.
//
// CONFIG is filled from the interview. A missing unit throws, so a placeholder
// cannot ship by accident.

// Every format a web route can serve. Which ones a route serves is declared by
// the route itself and checked below, so a format nobody implements is refused
// with a reason instead of an empty box. networks.md carries the source for
// every cell of that table.
export const FORMATS = [
  'display', 'infeed', 'inarticle', 'native', 'multiplex',
  'anchor', 'vignette', 'interstitial', 'rewarded',
];

export const CONFIG = {
  units: {}, // '<format>:<placement>' -> the route's own unit id
  route: {}, // values the chosen provider reads: client, networkCode, siteId, apsAccount, houseUrl
};

const state = { consent: false, route: null, bids: [], slots: new Map() };

export function configure(values = {}) {
  Object.assign(CONFIG.units, values.units || {});
  Object.assign(CONFIG.route, values.route || {});
}

export function useRoute(provider) {
  if (state.route && state.route !== provider) {
    throw new Error('one route only: ' + state.route.id + ' is already the route');
  }
  state.route = provider;
  return provider;
}

export function useBids(provider) {
  if (!state.bids.includes(provider)) state.bids.push(provider);
  return provider;
}

// The only gate. Called from the consent platform's callback.
export function setConsent(granted) {
  state.consent = Boolean(granted);
}

export function canRequestAds() {
  return state.consent;
}

// A framework that created the tag itself says so, so the loader below never
// creates a second one.
export function markTagReady() {
  if (state.route) state.route.tagReady = true;
}

export function loadTag() {
  if (!state.route) throw new Error('no route: import one route file first');
  return state.route.loadTag();
}

export function unitFor(format, placement) {
  const unit = CONFIG.units[format + ':' + placement];
  if (!unit) throw new Error('no ad unit for ' + format + ':' + placement + ': ask the user, do not invent one');
  return unit;
}

// Registers one slot on one element. Idempotent per placement: a live slot is
// returned instead of a second slot on the same element.
export function define(placement, format, element, options = {}) {
  if (!canRequestAds()) return null;
  const live = state.slots.get(placement);
  if (live) return live;
  if (!state.route) throw new Error('no route: import one route file before define()');
  const served = state.route.formats || [];
  if (served.indexOf(format) === -1) {
    throw new Error(state.route.id + ' does not serve ' + format + ': networks.md has the formats each route has');
  }
  if (!element || !element.id) throw new Error('a slot element needs an id before define(): ' + placement);
  const slot = state.route.define({ placement, format, element, unit: unitFor(format, placement), options });
  if (slot) state.slots.set(placement, slot);
  return slot;
}

export function show(placement) {
  if (!canRequestAds()) return false;
  const slot = state.slots.get(placement);
  if (!slot || !state.route) return false;
  return state.route.show(slot, { bids: state.bids });
}

export function destroy(placement) {
  const slot = state.slots.get(placement);
  if (!slot) return;
  state.slots.delete(placement);
  if (state.route) state.route.destroy(slot);
}

export function destroyAll() {
  [...state.slots.keys()].forEach(destroy);
}

export function refresh(placement) {
  if (!canRequestAds() || !state.route) return false;
  const slot = state.slots.get(placement);
  if (!slot) return false;
  return state.route.refresh(slot);
}

export const adsCore = {
  configure, useRoute, useBids, setConsent, canRequestAds, markTagReady, loadTag,
  define, show, destroy, destroyAll, refresh,
};
