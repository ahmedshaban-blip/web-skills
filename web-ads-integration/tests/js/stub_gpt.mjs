// The documented GPT surface, and the two vendor objects the examples use. A
// call the reference does not allow fails here the way it fails in a browser.

export function installGpt(window) {
  const calls = {
    defineSlot: [],
    defineOutOfPageSlot: [],
    display: [],
    refresh: [],
    destroySlots: [],
    enableServices: 0,
    events: {},
    badDiv: [],
  };

  function slot(div) {
    return {
      addService() {
        return this;
      },
      getSlotElementId() {
        return div;
      },
    };
  }

  const pubads = {
    addEventListener(name, handler) {
      calls.events[name] = calls.events[name] || [];
      calls.events[name].push(handler);
    },
    refresh(slots) {
      calls.refresh.push(slots);
    },
  };

  window.googletag = {
    cmd: { push: (fn) => fn() },
    enums: { OutOfPageFormat: { INTERSTITIAL: 'INTERSTITIAL', REWARDED: 'REWARDED' } },
    pubads: () => pubads,
    // The reference types the third argument as the div's id. An element is not
    // an id, and this is where that mistake surfaces.
    defineSlot(path, size, div) {
      if (typeof div !== 'string') {
        calls.badDiv.push(div);
        throw new TypeError('defineSlot div must be the element id, got ' + typeof div);
      }
      const made = slot(div);
      calls.defineSlot.push({ path, size, div, made });
      return made;
    },
    defineOutOfPageSlot(path, format) {
      const made = slot(format);
      calls.defineOutOfPageSlot.push({ path, format, made });
      return calls.noOutOfPage ? null : made;
    },
    display(target) {
      calls.display.push(target);
    },
    enableServices() {
      calls.enableServices += 1;
    },
    destroySlots(slots) {
      calls.destroySlots.push(slots);
    },
    setConfig() {},
  };

  calls.fire = (name, event) => (calls.events[name] || []).forEach((handler) => handler(event));
  return calls;
}

// The APS library's own _aps map, fed by the adapter and consumed here the way
// Amazon's library consumes it.
export function installAps(window, accountID) {
  const calls = { events: [], attached: [] };
  const store = new Map();
  window._aps = new Map([
    [
      accountID,
      {
        store,
        queue: {
          push(event) {
            calls.events.push(event.type);
            if (event.type === 'ad/targeting/fetch') {
              store.set('ad/attachTargeting', (options) => calls.attached.push(options));
            }
            event.detail.resolve();
          },
        },
      },
    ],
  ]);
  return calls;
}

export function installEzoic(window) {
  const calls = { shown: [] };
  window.ezstandalone = {
    cmd: { push: (fn) => fn() },
    showAds(options) {
      calls.shown.push(options);
    },
  };
  return calls;
}
