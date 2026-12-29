// ads_show.js - asking a slot for an ad, and one method per format.
// Copy to src/ads/ads_show.js beside ads_core.js.
//
// The core builds this with its own registry, so this file holds the rules about
// asking rather than about defining: one request per slot, a format reached only
// through its own method, a spent out-of-page slot rebuilt, and the room check
// that catches the slot nobody can see.
import { log, hasSpace, describe } from './ads_diag.js';

export function createShow({ state, gate, define, destroy }) {
  function show(placement) {
    const slot = state.slots.get(placement);
    if (!slot) {
      log(placement, 'failed', 'show before define: there is no slot to show');
      return false;
    }
    if (slot.pending || !gate.open()) {
      slot.wanted = true;
      log(placement, 'queued', gate.state.consent ? 'the show waits for the tag' : 'the show waits for consent');
      return true;
    }
    return request(slot);
  }

  // One method per format: a rewarded trigger calls showRewarded and nothing
  // else. Routed through the interstitial path the ad does not show and the
  // reward never fires.
  function showRewarded(placement) {
    return showFormat(placement, 'rewarded');
  }

  function showInterstitial(placement) {
    return showFormat(placement, 'interstitial');
  }

  function showFormat(placement, format) {
    const slot = state.slots.get(placement);
    if (slot && slot.format !== format) {
      throw new Error(placement + ' is a ' + slot.format + ' slot, not ' + format + ': one method per format');
    }
    return show(placement);
  }

  function request(slot) {
    if (slot.spent) return restart(slot.placement);
    if (slot.requested) {
      log(slot.placement, 'already-requested', 'one request per slot: refresh() asks again');
      return false;
    }
    if (!hasSpace(slot.element)) {
      slot.reason = 'no-space';
      log(slot.placement, 'failed', 'no room for the ad: ' + describe(slot.element));
      return false;
    }
    slot.requested = true;
    const shown = state.route.show(slot, { bids: state.bids });
    log(slot.placement, shown ? 'requested' : 'failed', shown ? slot.format : 'the route refused the request');
    return Boolean(shown);
  }

  // An interstitial or a rewarded ad is single use. A spent one is rebuilt
  // before the next show, so the second ask is not an empty box.
  function restart(placement) {
    const recipe = state.recipes.get(placement);
    if (!recipe) return false;
    destroy(placement);
    define(placement, recipe.format, recipe.element, recipe.options);
    return show(placement);
  }

  function refresh(placement) {
    const slot = state.slots.get(placement);
    if (!slot || slot.pending || !state.route || !gate.state.consent) return false;
    return state.route.refresh(slot);
  }

  return { show, showRewarded, showInterstitial, request, restart, refresh };
}
