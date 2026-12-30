// Pure geometry and rhythm helpers for the DOM checks. No browser needed, so the
// arithmetic is testable on its own; render.mjs feeds these the real rects.

export function overlaps(a, b) {
  return !(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top);
}

export function overlappingPairs(rects, minArea = 16) {
  const pairs = [];
  for (let i = 0; i < rects.length; i += 1) {
    for (let j = i + 1; j < rects.length; j += 1) {
      const a = rects[i];
      const b = rects[j];
      if (a.area !== undefined && a.area < minArea) continue;
      if (b.area !== undefined && b.area < minArea) continue;
      if (overlaps(a, b)) pairs.push([a.id, b.id]);
    }
  }
  return pairs;
}

export function offViewport(rects, viewport, tolerance = 1) {
  const out = [];
  for (const rect of rects) {
    if (rect.right > viewport.width + tolerance || rect.left < -tolerance) out.push(rect.id);
  }
  return out;
}

export function horizontalScroll(scrollWidth, innerWidth, tolerance = 1) {
  return scrollWidth - innerWidth > tolerance;
}

export function clippedText(entries) {
  return entries
    .filter((entry) => entry.scrollWidth > entry.clientWidth + 1 || entry.scrollHeight > entry.clientHeight + 1)
    .map((entry) => entry.id);
}

// Every gap that is not a step of the token scale, with the nearest step so the
// report can say what it should have been.
export function spacingHistogram(values, scale, tolerance = 0.5) {
  const histogram = new Map();
  const offScale = [];
  for (const value of values) {
    const rounded = Math.round(value * 100) / 100;
    histogram.set(rounded, (histogram.get(rounded) || 0) + 1);
    const nearest = scale.reduce((best, step) => (Math.abs(step - rounded) < Math.abs(best - rounded) ? step : best), scale[0]);
    if (Math.abs(nearest - rounded) > tolerance) offScale.push({ value: rounded, nearest });
  }
  return {
    histogram: [...histogram.entries()].sort((a, b) => b[1] - a[1]).map(([value, count]) => ({ value, count })),
    offScale,
  };
}
