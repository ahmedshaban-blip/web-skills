// ads_gate.js - consent, readiness, and the replay that keeps a request alive.
// Copy to src/ads/ads_gate.js beside ads_core.js.
//
// Two things decide whether a slot may ask for an ad: the consent platform has
// answered, and the vendor API is up. Either can land after the page has
// rendered, so a request that arrives early is kept on its slot and replayed
// when the gate opens. A dropped request is the quietest way for an ad never to
// appear: nothing is logged, and the box stays empty for the whole visit.
import { log } from './ads_diag.js';

export function createGate(replay) {
  const state = {
    consent: false,
    ready: false,
    fired: false,
    tag: { state: 'idle', since: null },
    watchers: [],
  };

  function open() {
    return state.consent && state.ready;
  }

  // The only gate. Called from the consent platform's callback.
  function setConsent(granted) {
    state.consent = Boolean(granted);
    log('core', granted ? 'consent-granted' : 'consent-denied');
    drain();
  }

  // The route says the vendor API is up. Google's own rule: the script's load
  // event is not readiness (googletag.apiReady is), so a route calls this from
  // inside its command queue, never from a script listener.
  function markReady(route) {
    if (state.ready) return;
    state.ready = true;
    if (route) route.tagReady = true;
    log('core', 'tag-ready', route ? route.id : 'no route');
    drain();
  }

  // A tag that never arrives is a named reason, not a silence: an ad blocker, a
  // DNS filter and a CSP all land here.
  function markFailed(reason) {
    state.tag = { state: 'failed', since: state.tag.since };
    log('core', 'tag-failed', reason);
  }

  function markLoading() {
    state.tag = { state: 'loading', since: new Date().toISOString() };
  }

  // Fires once when the gate opens, so a page that rendered first builds its
  // slots instead of showing an empty box for the whole visit.
  function onReady(fn) {
    state.watchers.push(fn);
    if (open()) fn();
    return () => {
      const at = state.watchers.indexOf(fn);
      if (at !== -1) state.watchers.splice(at, 1);
    };
  }

  function drain() {
    if (!open()) return;
    replay();
    if (state.fired) return;
    state.fired = true;
    state.watchers.splice(0).forEach((fn) => {
      try {
        fn();
      } catch (error) {
        log('core', 'failed', error.message);
      }
    });
  }

  return { state, open, setConsent, markReady, markFailed, markLoading, onReady, drain };
}
