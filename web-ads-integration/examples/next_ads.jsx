// The one Next.js example. Copy to src/ads/AdTag.jsx and src/ads/AdSlot.jsx,
// and put <AdTag /> in the root layout so the tag mounts once for the app.
//
// App router: this file is a client component, the page around it can stay a
// server component. Pages router: the same two components, imported from
// pages/_app.jsx instead of the layout.
'use client';

import { useEffect, useRef } from 'react';
import { adsCore } from './ads_core.js';

// The tag itself. Mount it once, in the layout, not inside a page.
//
// The route provider owns its scripts: AdSense needs one with the client in the
// URL, APS needs two, Ezoic needs four in a fixed order. So the tag comes from
// adsCore.loadTag(), which is the only place a script element is created, and
// not from a URL typed here. A site that already loads its tag itself keeps
// next/script and calls adsCore.markTagReady() on load instead.
export function AdTag() {
  useEffect(() => {
    adsCore.loadTag();
  }, []);
  return null;
}

export function AdSlot({ placement, format = 'display', sizes = undefined, apsSizes = undefined, onReward = undefined }) {
  const ref = useRef(null);

  useEffect(() => {
    const element = ref.current;
    if (!element) return undefined;

    // The gate can open after hydration, so the core keeps the request and
    // replays it, and this builds again when it does. A navigation that
    // remounts the slot destroys the old one in the cleanup below.
    // An ad that throws must not reach the app: a missing unit or a dead tag is
    // a log line here, never an exception in the page's own flow.
    const build = () => {
      try {
        adsCore.define(placement, format, element, { sizes, onReward });
        adsCore.show(placement);
      } catch (error) {
        console.warn('ad ' + placement + ' skipped:', error.message);
      }
    };
    build();
    const stop = adsCore.onReady(build);

    return () => {
      stop();
      adsCore.destroy(placement);
    };
  }, [placement, format, sizes, onReward]);

  return (
    <div
      id={'ad-slot-' + placement}
      ref={ref}
      className="ad-slot"
      data-placement={placement}
      data-aps-sizes={apsSizes}
      // Rendered on the server as an empty box with its height already
      // reserved: no hydration mismatch, and no shift when the ad fills.
      style={{ minHeight: 'var(--ad-slot-height)', overflow: 'hidden' }}
      suppressHydrationWarning
    />
  );
}
