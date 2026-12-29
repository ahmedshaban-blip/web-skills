// The one React example. Copy to src/ads/AdSlot.jsx.
//
// Google ships no React package: this is the official sample's approach, a
// plain effect over the tag. The element is empty until the effect runs, so
// nothing about the ad exists during render or on the server.
import { useEffect, useRef } from 'react';
import { adsCore } from './ads_core';

export function AdSlot({ placement, format = 'display', sizes, onReward }) {
  const ref = useRef(null);

  useEffect(() => {
    const element = ref.current;
    if (!element || !adsCore.canRequestAds()) return undefined;

    adsCore.define(placement, format, element, { sizes, onReward });
    adsCore.show(placement);

    // Development builds run this twice. define() is idempotent per placement,
    // and this cleanup frees the slot before the second run.
    return () => adsCore.destroy(placement);
  }, [placement, format, sizes, onReward]);

  return (
    <div
      ref={ref}
      className="ad-slot"
      data-placement={placement}
      // The height is reserved here, before any ad exists, so nothing shifts.
      style={{ minHeight: 'var(--ad-slot-height)', overflow: 'hidden' }}
    />
  );
}

// On a route change the page unmounts, the cleanup destroys its slots, and the
// next page defines its own. A slot left alive over a removed element is the
// bug this pattern exists to prevent.
//
// Usage: <AdSlot placement="article-end" format="display" />
