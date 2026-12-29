// admanager_route.js - Google Ad Manager, the route that can hold several
// networks. Copy to src/ads/admanager_route.js.
//
// It is also the mediation route: partners bid inside Ad Manager through Open
// Bidding, so their code never lands on the page (mediation.md). Import this
// file for its side effect: it registers itself as the route.
import { CONFIG, useRoute, markTagReady, markTagFailed } from './ads_core.js';
import { log } from './ads_diag.js';

const TAG = 'https://securepubads.g.doubleclick.net/tag/js/gpt.js';
const OUT_OF_PAGE = { interstitial: 'INTERSTITIAL', rewarded: 'REWARDED' };

const state = { loaded: false, enabled: false, watched: false, byGpt: new Map() };

function gpt() {
  // The cast keeps checkJs on for everything else: the vendor global is not in
  // the DOM types, and the tag creates it on the page.
  /** @type {any} */
  const host = window;
  host.googletag = host.googletag || { cmd: [] };
  // Typed as the vendor's own global, so every call below is checked against
  // Google's published types when the samples are built.
  /** @type {typeof googletag} */
  return host.googletag;
}

// What the tag reports is the only evidence an ad exists: a slot that displayed
// is not a slot that filled. slotRenderEnded carries isEmpty, and an out-of-page
// slot is spent once it has rendered.
function watch(gt) {
  if (state.watched) return;
  state.watched = true;
  gt.pubads().addEventListener('slotRenderEnded', (event) => {
    const slot = state.byGpt.get(event.slot);
    if (!slot) return;
    slot.filled = !event.isEmpty;
    slot.empty = Boolean(event.isEmpty);
    if (OUT_OF_PAGE[slot.format]) slot.spent = true;
    log(slot.placement, slot.empty ? 'empty' : 'filled',
      event.isEmpty ? 'no ad came back: demand, targeting, or no line item' : 'rendered');
  });
  gt.pubads().addEventListener('rewardedSlotClosed', (event) => {
    const slot = state.byGpt.get(event.slot);
    if (!slot) return;
    slot.spent = true;
    log(slot.placement, 'closed', 'a rewarded slot is single use: the next show builds a new one');
  });
}

export const adManagerRoute = {
  id: 'adManager',
  // Native is a native ad unit with a native style, requested as a fluid slot.
  // Anchor and vignette are AdSense Auto ads formats and are not here on
  // purpose: this route does not have them.
  formats: ['display', 'infeed', 'inarticle', 'native', 'interstitial', 'rewarded'],
  tagReady: false,

  loadTag() {
    if (state.loaded || this.tagReady) return;
    if (!CONFIG.route.networkCode) throw new Error('no Ad Manager network code: see prerequisites.md');
    state.loaded = true;
    const tag = document.createElement('script');
    tag.async = true;
    tag.crossOrigin = 'anonymous';
    tag.src = TAG;
    // A tag that never arrives is named here, not left as silence.
    tag.onerror = () => markTagFailed('gpt.js did not load: an ad blocker, a DNS filter or a CSP');
    document.head.appendChild(tag);
    const gt = gpt();
    // Readiness is the command queue running, never the script's load event.
    gt.cmd.push(() => {
      // A strict CSP needs cross-domain rendering, set before any slot exists.
      if (CONFIG.route.csp) gt.setConfig({ safeFrame: { forceSafeFrame: true } });
      markTagReady();
    });
  },

  // defineSlot takes the element's id, not the element. A slot that cannot be
  // created comes back null and is reported as empty instead of throwing.
  /**
   * @param {{ placement: string, format: string, element: HTMLElement, unit: string, options: any }} args
   */
  define({ placement, format, element, unit, options }) {
    const gt = gpt();
    const path = '/' + CONFIG.route.networkCode + '/' + unit;
    const slot = { id: 'adManager', placement, format, element, path, empty: false, rewarded: false };
    gt.cmd.push(() => {
      const gptSlot = OUT_OF_PAGE[format]
        ? gt.defineOutOfPageSlot(path, gt.enums.OutOfPageFormat[OUT_OF_PAGE[format]])
        : gt.defineSlot(path, options.sizes || 'fluid', element.id);
      if (!gptSlot) {
        slot.empty = true;
        log(placement, 'empty', 'the tag returned no slot: the page or the device does not support ' + format);
        return;
      }
      gptSlot.addService(gt.pubads());
      if (!state.enabled) {
        state.enabled = true;
        gt.enableServices();
      }
      slot.gptSlot = gptSlot;
      state.byGpt.set(gptSlot, slot);
      watch(gt);
      if (format === 'rewarded' && typeof options.onReward === 'function') {
        gt.pubads().addEventListener('rewardedSlotGranted', (event) => {
          if (event.slot !== gptSlot || slot.rewarded) return;
          slot.rewarded = true;
          options.onReward(event);
        });
      }
    });
    return slot;
  },

  // Display first, then any registered bid, then the request: Amazon's order,
  // and it composes with disableInitialLoad from consent.md.
  /** @param {any} slot @param {{ bids?: any[] }} [state] */
  show(slot, { bids = [] } = {}) {
    const gt = gpt();
    gt.cmd.push(() => {
      if (!slot.gptSlot) return;
      gt.display(slot.gptSlot);
      if (!bids.length) return;
      Promise.all(bids.map((bid) => bid.prepare([slot], adManagerRoute)))
        .then(() => gt.pubads().refresh([slot.gptSlot]))
        .catch(() => gt.pubads().refresh([slot.gptSlot]));
    });
    return true;
  },

  refresh(slot) {
    if (!slot.gptSlot) return false;
    const gt = gpt();
    gt.cmd.push(() => gt.pubads().refresh([slot.gptSlot]));
    return true;
  },

  destroy(slot) {
    if (!slot.gptSlot) return;
    const gt = gpt();
    const doomed = slot.gptSlot;
    slot.gptSlot = null;
    state.byGpt.delete(doomed);
    gt.cmd.push(() => gt.destroySlots([doomed]));
  },
};

useRoute(adManagerRoute);
export default adManagerRoute;
