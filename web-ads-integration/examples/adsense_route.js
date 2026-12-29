// adsense_route.js - Google AdSense, the simple route. Copy to src/ads/adsense_route.js.
//
// The route owns three things: its tag, the unit markup, and the push. Import
// this file for its side effect: it registers itself as the route, and importing
// a second route file throws.
//
// AdSense has no refresh call, no test mode and no rewarded format. Read
// decisions.md before choosing it.
import { CONFIG, useRoute, markTagFailed } from './ads_core.js';

const TAG = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js';

// The unit attribute each AdSense format asks for. Anchor and vignette are Auto
// ads settings, not units: the tag decides, and there is no ins to push.
const AD_FORMAT = { infeed: 'fluid', inarticle: 'fluid', multiplex: 'autorelaxed' };
const AUTO_ADS = ['anchor', 'vignette'];

const state = { loaded: false };

export const adsenseRoute = {
  id: 'adsense',
  formats: ['display', 'infeed', 'inarticle', 'multiplex', 'anchor', 'vignette'],
  tagReady: false,

  loadTag() {
    if (state.loaded || this.tagReady) return;
    const client = CONFIG.route.client;
    if (!client) throw new Error('no AdSense client: see prerequisites.md');
    state.loaded = true;
    const tag = document.createElement('script');
    tag.async = true;
    tag.crossOrigin = 'anonymous';
    tag.src = TAG + '?client=' + encodeURIComponent(client);
    // A tag that never arrives is named here, not left as silence.
    tag.onerror = () => markTagFailed('adsbygoogle.js did not load: an ad blocker, a DNS filter or a CSP');
    document.head.appendChild(tag);
    // AdSense documents no readiness flag: its push array is the queue, so the
    // tag can be asked as soon as it is on the page.
    this.tagReady = true;
  },

  // The unit is the ins element: the push below renders the last unrendered ins
  // on the page, so the core creates it here and never relies on page markup.
  /**
   * @param {{ placement: string, format: string, element: HTMLElement, unit: string, options: any }} args
   */
  define({ placement, format, element, unit }) {
    if (AUTO_ADS.indexOf(format) !== -1) {
      return { id: 'adsense', placement, format, element, unit, auto: true, pushed: false };
    }
    const ins = element.ownerDocument.createElement('ins');
    ins.className = 'adsbygoogle';
    ins.style.display = 'block';
    ins.dataset.adClient = CONFIG.route.client;
    ins.dataset.adSlot = String(unit);
    ins.dataset.adFormat = AD_FORMAT[format] || 'auto';
    ins.dataset.fullWidthResponsive = 'true';
    element.appendChild(ins);
    return { id: 'adsense', placement, format, element, ins, unit, pushed: false };
  },

  // One push per unit, ever. A second push for the same ins is the most common
  // cause of a slot that renders empty.
  show(slot) {
    if (slot.auto) return true;
    if (slot.pushed) return true;
    slot.pushed = true;
    /** @type {any} */
    const host = window;
    host.adsbygoogle = host.adsbygoogle || [];
    host.adsbygoogle.push({});
    return true;
  },

  // AdSense has no refresh API. A new pageview is a new push, and that is all.
  refresh() {
    return false;
  },

  destroy(slot) {
    slot.pushed = false;
    if (slot.auto) return;
    if (slot.ins && slot.ins.parentNode) slot.ins.parentNode.removeChild(slot.ins);
  },
};

useRoute(adsenseRoute);
export default adsenseRoute;
