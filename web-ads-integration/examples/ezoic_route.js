// ezoic_route.js - Ezoic, which runs its own auction. Copy to src/ads/ezoic_route.js.
//
// Ezoic is a route, not a bid source: it fills the slot itself, it owns the
// auction, and the site's code only places a placeholder and asks for an ad.
// It is also a mediator, so a site on Ezoic does not also run Ad Manager: two
// auctions on one page is a defect, and useRoute() throws on the second route.
//
// Scripts, placeholder id and the showAds call are Ezoic's JavaScript
// integration as their docs state it. Read versions.md before trusting this
// from memory: their integration has three shapes and the JavaScript one is
// the recommended one.
import { CONFIG, useRoute, markTagFailed } from './ads_core.js';

const PRIVACY = ['https://cmp.gatekeeperconsent.com/min.js', 'https://the.gatekeeperconsent.com/cmp.min.js'];
const HEADER = 'https://www.ezojs.com/ezoic/sa.min.js';
const ANALYTICS = 'https://ezoicanalytics.com/analytics.js';
const PLACEHOLDER = 'ezoic-pub-ad-placeholder-';

const state = { loaded: false };

function ez() {
  /** @type {any} */
  const host = window;
  host.ezstandalone = host.ezstandalone || {};
  host.ezstandalone.cmd = host.ezstandalone.cmd || [];
  return host.ezstandalone;
}

function tag(src, ordered) {
  const script = document.createElement('script');
  script.src = src;
  script.onerror = () => markTagFailed(src + ' did not load: an ad blocker, a DNS filter or a CSP');
  if (ordered) {
    // Ezoic requires the privacy scripts first, and Cloudflare must not move them.
    script.async = false;
    script.setAttribute('data-cfasync', 'false');
  } else {
    script.async = true;
  }
  document.head.appendChild(script);
}

export const ezoicRoute = {
  id: 'ezoic',
  // Ezoic decides the unit shape per placement, so a page asks for a placement,
  // not for a format. Everything else is theirs to test and fill.
  formats: ['display'],
  tagReady: false,

  loadTag() {
    if (state.loaded || this.tagReady) return;
    if (!CONFIG.route.ezoicSiteId) throw new Error('no Ezoic site id: see prerequisites.md');
    state.loaded = true;
    ez();
    PRIVACY.forEach((src) => tag(src, true));
    tag(HEADER, false);
    tag(ANALYTICS, false);
    // Ezoic documents no readiness flag either: ezstandalone.cmd is the queue.
    this.tagReady = true;
  },

  // The element id is Ezoic's: their script looks the placeholder up by it, so
  // the core writes it and the page does not have to.
  /**
   * @param {{ placement: string, format: string, element: HTMLElement, unit: string, options: any }} args
   */
  define({ placement, format, element, unit }) {
    const id = PLACEHOLDER + unit;
    element.id = id;
    return { id: 'ezoic', placement, format, element, unit, shown: false };
  },

  // The unit is the placement id from the Ezoic dashboard. showAds activates it;
  // Ezoic decides the size, the demand and whether anything fills.
  show(slot) {
    if (slot.shown) return true;
    slot.shown = true;
    const lib = ez();
    lib.cmd.push(() => lib.showAds({ id: Number(slot.unit), required: true }));
    return true;
  },

  // Ezoic has no per-slot refresh call. A new pageview re-calls showAds, which
  // their dynamic-content guide asks for, and that is the only refresh there is.
  refresh() {
    return false;
  },

  destroy(slot) {
    slot.shown = false;
    slot.element.innerHTML = '';
  },
};

useRoute(ezoicRoute);
export default ezoicRoute;
