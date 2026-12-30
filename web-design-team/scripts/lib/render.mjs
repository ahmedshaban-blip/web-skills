// The render layer: Playwright and axe are optional, and when they are missing
// the checks are skipped with a reason. A skipped check is never a pass.

import { clippedText, horizontalScroll, offViewport, overlappingPairs, spacingHistogram } from './geometry.mjs';

export async function loadPlaywright() {
  try {
    const mod = await import('playwright');
    return mod.chromium ? mod : (mod.default && mod.default.chromium ? mod.default : null);
  } catch {
    return null;
  }
}

export async function loadAxe() {
  try {
    const mod = await import('axe-core');
    return mod.default && mod.default.source ? mod.default.source : mod.source || null;
  } catch {
    return null;
  }
}

// Runs inside the page. Returns only what the checks need, so the report stays
// small and the model never reads the whole DOM.
export const SNAPSHOT = `(() => {
  const nodes = [...document.querySelectorAll('body *')].slice(0, 800);
  const rects = [];
  const texts = [];
  const families = new Set();
  const gaps = [];
  nodes.forEach((node, index) => {
    const box = node.getBoundingClientRect();
    if (box.width < 1 || box.height < 1) return;
    const style = getComputedStyle(node);
    if (style.visibility === 'hidden' || style.display === 'none') return;
    const id = (node.getAttribute('data-testid') || node.tagName.toLowerCase()) + '#' + index;
    rects.push({ id, left: box.left, top: box.top, right: box.right, bottom: box.bottom,
                 width: box.width, height: box.height, area: box.width * box.height });
    families.add(style.fontFamily.split(',')[0].replace(/["']/g, '').trim());
    if (node.children.length === 0 && node.textContent.trim()) {
      texts.push({ id, scrollWidth: node.scrollWidth, clientWidth: node.clientWidth,
                   scrollHeight: node.scrollHeight, clientHeight: node.clientHeight,
                   overflow: style.overflow });
    }
    const next = node.nextElementSibling;
    if (next) {
      const other = next.getBoundingClientRect();
      const gap = Math.round((other.top - box.bottom) * 100) / 100;
      if (gap > 0 && gap < 200) gaps.push(gap);
    }
  });
  return { scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
           innerHeight: window.innerHeight, rects, texts, gaps, families: [...families] };
})()`;

export async function renderMatrix({ chromium, url, cells, outDir, axeSource }) {
  const browser = await chromium.launch();
  const shots = [];
  const findings = [];
  const skipped = [];
  try {
    for (const cell of cells) {
      const context = await browser.newContext({
        viewport: { width: cell.viewport, height: 900 },
        colorScheme: cell.theme,
        locale: cell.locale === 'ar' ? 'ar-EG' : 'en-US',
      });
      const page = await context.newPage();
      await page.goto(url, { waitUntil: 'load' });
      if (cell.locale === 'ar') {
        await page.evaluate(() => { document.documentElement.setAttribute('dir', 'rtl'); });
      }
      await page.waitForTimeout(300);
      const name = `${cell.viewport}-${cell.theme}-${cell.locale}`;
      const shot = `${outDir}/${name}.png`;
      await page.screenshot({ path: shot, fullPage: true });
      shots.push(shot);
      const snapshot = await page.evaluate(SNAPSHOT);
      findings.push(...domFindings(snapshot, cell, shot));
      if (axeSource) {
        await page.addScriptTag({ content: axeSource });
        const result = await page.evaluate(async () => await window.axe.run(document, {
          runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
        }));
        findings.push(...axeFindings(result, cell));
      } else {
        skipped.push({ check: `axe@${name}`, reason: 'axe-core is not installed' });
      }
      await context.close();
    }
  } finally {
    await browser.close();
  }
  return { shots, findings, skipped };
}

export function domFindings(snapshot, cell, shot) {
  const where = `${cell.viewport}/${cell.theme}/${cell.locale}`;
  const findings = [];
  const add = (rule, severity, message, evidence) => findings.push({
    id: `${rule}:${where}`, rule, severity, dimension: 'design', label: 'measured',
    confidence: 'high', evidence: { kind: 'measure', where, crop: shot, ...evidence }, message,
  });
  if (horizontalScroll(snapshot.scrollWidth, snapshot.innerWidth)) {
    add('horizontal-scroll', 'P0', `the page scrolls sideways: ${snapshot.scrollWidth}px in a ${snapshot.innerWidth}px viewport`, { value: snapshot.scrollWidth - snapshot.innerWidth });
  }
  const outside = offViewport(snapshot.rects, { width: snapshot.innerWidth });
  if (outside.length) add('off-viewport', 'P1', `${outside.length} element(s) sit outside the viewport: ${outside.slice(0, 5).join(', ')}`, { value: outside.length });
  const clipped = clippedText(snapshot.texts);
  if (clipped.length) add('clipped-text', 'P1', `${clipped.length} text node(s) are clipped: ${clipped.slice(0, 5).join(', ')}`, { value: clipped.length });
  const overlaps = overlappingPairs(snapshot.rects);
  if (overlaps.length) add('overlap', 'P1', `${overlaps.length} overlapping pair(s): ${overlaps.slice(0, 3).map((p) => p.join(' / ')).join('; ')}`, { value: overlaps.length });
  if (snapshot.families.length > 2) add('font-families', 'P2', `${snapshot.families.length} font families on one page: ${snapshot.families.join(', ')}`, { value: snapshot.families.length });
  return findings;
}

export function axeFindings(result, cell) {
  const where = `${cell.viewport}/${cell.theme}/${cell.locale}`;
  return (result.violations || []).map((violation) => ({
    id: `axe:${violation.id}:${where}`,
    rule: `axe-${violation.id}`,
    severity: violation.impact === 'critical' || violation.impact === 'serious' ? 'P0' : 'P1',
    dimension: 'a11y',
    label: 'measured',
    confidence: 'high',
    evidence: { kind: 'measure', where, value: violation.nodes.length },
    message: `${violation.help} (${violation.nodes.length} node(s))`,
  }));
}

export function spacingFindings(snapshot, scale, cell) {
  const { offScale } = spacingHistogram(snapshot.gaps, scale);
  if (!offScale.length) return [];
  return [{
    id: `off-scale-spacing:${cell.viewport}`, rule: 'off-scale-spacing', severity: 'P2',
    dimension: 'design', label: 'measured', confidence: 'high',
    evidence: { kind: 'measure', where: `${cell.viewport}px`, value: offScale.length },
    message: `${offScale.length} gap(s) are off the token scale, e.g. ${offScale[0].value}px instead of ${offScale[0].nearest}px`,
  }];
}
