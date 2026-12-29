// aps_bids.js - Amazon Publisher Services bids into the Ad Manager route.
// Copy to src/ads/aps_bids.js.
//
// APS is not a route: it does not own a slot. It fetches bids for slots the Ad
// Manager route defined, attaches them as targeting, and the route requests the
// ad. Amazon's Web SDK is in beta, and networks.md says so wherever APS appears.
import { CONFIG, useBids } from './ads_core.js';

const CONFIG_HOST = 'https://config.aps.amazon-adsystem.com/configs/';
const CLIENT = 'https://client.aps.amazon-adsystem.com/publisher.js';
const TIMEOUT_MS = 1200;

function account() {
  const id = CONFIG.route.apsAccount;
  if (!id) throw new Error('no APS account id: see prerequisites.md');
  return id;
}

// The object Amazon's guide defines over the library's own _aps map. record()
// queues an event and returns the promise the library resolves; read() returns
// what the library stored for that event.
function aps() {
  const accountID = account();
  /** @type {any} */
  const host = window;
  host._aps = host._aps || new Map();
  if (!host._aps.has(accountID)) host._aps.set(accountID, { queue: [], store: new Map() });
  return {
    accountID,
    record(name, detail) {
      return new Promise((resolve, reject) => {
        host._aps.get(accountID).queue.push(new CustomEvent(name, { detail: { ...detail, resolve, reject } }));
      });
    },
    read(name) {
      return host._aps.get(accountID).store.get(name);
    },
  };
}

function load(src, priority) {
  const tag = document.createElement('script');
  tag.async = true;
  tag.src = src;
  if (priority) tag.setAttribute('fetchpriority', 'high');
  document.head.appendChild(tag);
}

export const apsBids = {
  id: 'aps',

  loadTag() {
    const preconnect = document.createElement('link');
    preconnect.rel = 'preconnect';
    preconnect.href = 'https://aax.amazon-adsystem.com';
    document.head.appendChild(preconnect);
    load(CONFIG_HOST + encodeURIComponent(account()), true);
    load(CLIENT, true);
  },

  // Called by the route between display and the request. A bid never holds the
  // reader: the request goes out when the bid answers or when the timer ends.
  async prepare(slots) {
    const lib = aps();
    const ids = slots.map((slot) => slot.element.id);
    lib.record('ad/slot/define', {
      item: slots.map((slot) => ({
        id: slot.element.id,
        spec: { placement: { tagid: slot.placement, display: { displayfmt: sizes(slot) } } },
      })),
    });
    const timer = new Promise((resolve) => setTimeout(resolve, TIMEOUT_MS));
    await Promise.race([lib.record('ad/targeting/fetch', { itemIds: ids }), timer]).catch(() => {});
    /** @type {any} */
    const host = window;
    host.googletag = host.googletag || { cmd: [] };
    host.googletag.cmd.push(() => {
      const attach = lib.read('ad/attachTargeting');
      if (typeof attach === 'function') attach({ itemIds: ids, adServer: 'googletag' });
    });
  },
};

// APS needs the size of every slot it bids on, and a size it was not given is
// not a size this skill invents.
function sizes(slot) {
  const given = slot.element.dataset.apsSizes || '';
  const pairs = given.split(',').filter(Boolean).map((pair) => {
    const [w, h] = pair.split('x').map(Number);
    return { w, h };
  });
  if (!pairs.length) throw new Error('APS needs data-aps-sizes on ' + slot.placement + ', like 300x250');
  return pairs;
}

useBids(apsBids);
export default apsBids;
