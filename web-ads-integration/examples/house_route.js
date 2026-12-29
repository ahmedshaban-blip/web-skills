// house_route.js - a house ad server, the site's own endpoint. Copy to
// src/ads/house_route.js.
//
// No vendor and no SDK: the site serves its own creatives, so this file is the
// whole integration. It is the route for a direct sponsor, a promo, or a
// network this skill has no adapter for and the user does not want a mediator
// for. Fill is the user's own inventory, and the skill says so.
//
// The creative comes back as JSON, never as markup: an endpoint that returns
// HTML is a script injection waiting for one bad ad, so this file builds the
// nodes itself.
import { CONFIG, useRoute } from './ads_core.js';

function endpoint() {
  const url = CONFIG.route.houseUrl;
  if (!url) throw new Error('no house ad endpoint: see prerequisites.md');
  return url;
}

function request(slot) {
  const url = new URL(endpoint(), window.location.href);
  url.searchParams.set('placement', slot.placement);
  url.searchParams.set('format', slot.format);
  return fetch(url.toString(), { credentials: 'same-origin' }).then((response) => {
    if (!response.ok) throw new Error('house ad endpoint answered ' + response.status);
    return response.json();
  });
}

// A creative is { href, src, alt, label }. Anything missing leaves the slot
// empty, which collapses: a house slot that cannot fill must not leave a gap.
function render(slot, creative) {
  if (!creative || !creative.href || !creative.src) return false;
  const link = document.createElement('a');
  link.href = creative.href;
  link.rel = 'sponsored noopener';
  link.dataset.houseAd = slot.placement;
  const image = document.createElement('img');
  image.src = creative.src;
  image.alt = creative.alt || '';
  image.loading = 'lazy';
  link.appendChild(image);
  slot.element.replaceChildren(link);
  return true;
}

export const houseRoute = {
  id: 'house',
  formats: ['display'],
  tagReady: true, // nothing to load: the endpoint is the integration

  loadTag() {},

  /**
   * @param {{ placement: string, format: string, element: HTMLElement, unit: string, options: any }} args
   */
  define({ placement, format, element, unit }) {
    return { id: 'house', placement, format, element, unit, filled: false };
  },

  // The gate has already passed: the core refuses to call this without consent.
  show(slot) {
    request(slot)
      .then((creative) => {
        slot.filled = render(slot, creative);
        if (!slot.filled) slot.element.replaceChildren();
      })
      .catch(() => {
        slot.filled = false;
        slot.element.replaceChildren();
      });
    return true;
  },

  refresh(slot) {
    return houseRoute.show(slot);
  },

  destroy(slot) {
    slot.element.replaceChildren();
  },
};

useRoute(houseRoute);
export default houseRoute;
