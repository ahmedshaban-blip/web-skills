// The one Next.js example. Copy to src/ads/AdSlot.jsx, and put <AdTag /> in
// the root layout so the tag mounts once for the whole app.
//
// App router: this file is a client component, the page around it can stay a
// server component. Pages router: the same two components, imported from
// pages/_app.jsx instead of the layout.
'use client';

import Script from 'next/script';
import { useEffect, useRef } from 'react';
import { adsCore, markTagReady } from './ads_core';

// The tag itself. Mount it once, in the layout, not inside a page.
export function AdTag() {
  return (
    <Script
      id="ad-tag"
      // afterInteractive is the default and is right here: the tag does not
      // have to exist before hydration. Use beforeInteractive only if a slot
      // must be defined in the head.
      strategy="afterInteractive"
      src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js"
      // The core is told the tag exists, so its own loader never adds a second one.
      onLoad={markTagReady}
    />
  );
}

export function AdSlot({ placement, format = 'display', sizes, onReward }) {
  const ref = useRef(null);

  useEffect(() => {
    const element = ref.current;
    if (!element || !adsCore.canRequestAds()) return undefined;

    adsCore.define(placement, format, element, { sizes, onReward });
    adsCore.show(placement);

    return () => adsCore.destroy(placement);
  }, [placement, format, sizes, onReward]);

  return (
    <div
      ref={ref}
      className="ad-slot"
      data-placement={placement}
      // Rendered on the server as an empty box with its height already
      // reserved: no hydration mismatch, and no shift when the ad fills.
      style={{ minHeight: 'var(--ad-slot-height)', overflow: 'hidden' }}
      suppressHydrationWarning
    />
  );
}
