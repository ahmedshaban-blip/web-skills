// The Tailwind adapter: read the project's scale, then catch classes that leave
// it. A class the scale does not carry is a finding, not a preference.

export const DEFAULT_SPACING = [
  0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 20,
  24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 64, 72, 80, 96,
];

const SPACING_PREFIX = /^(p|px|py|pt|pr|pb|pl|m|mx|my|mt|mr|mb|ml|gap|gap-x|gap-y|space-x|space-y|w|h|min-w|min-h|max-w|max-h|top|right|bottom|left|inset|inset-x|inset-y|size|translate-x|translate-y)-(-?\d+(?:\.\d+)?|\[[^\]]+\])$/;

function toPx(value) {
  const text = String(value).trim();
  if (text.endsWith('rem')) return parseFloat(text) * 16;
  if (text.endsWith('px')) return parseFloat(text);
  if (text.endsWith('em')) return parseFloat(text) * 16;
  return parseFloat(text);
}

// Reads `spacing: { ... }` out of a tailwind config without executing it. When
// the object cannot be read, the default scale is used and the report says so.
export function readSpacing(configText) {
  if (!configText) return { scale: [...DEFAULT_SPACING], source: 'default' };
  const match = /spacing\s*:\s*\{([\s\S]*?)\}/.exec(configText);
  if (!match) return { scale: [...DEFAULT_SPACING], source: 'default' };
  const scale = [];
  const entry = /["']?([\w.-]+)["']?\s*:\s*["']([^"']+)["']/g;
  let found;
  while ((found = entry.exec(match[1])) !== null) {
    const px = toPx(found[2]);
    if (!Number.isNaN(px)) scale.push(Math.round((px / 4) * 100) / 100);
  }
  if (!scale.length) return { scale: [...DEFAULT_SPACING], source: 'default' };
  return { scale: scale.sort((a, b) => a - b), source: 'config' };
}

export function offScaleClasses(files, spacing) {
  const scale = new Set(spacing);
  const findings = [];
  for (const file of files) {
    if (!/\.(jsx?|tsx?|html?|vue|svelte)$/i.test(file.path)) continue;
    const lines = String(file.text).split('\n');
    lines.forEach((line, index) => {
      const classes = line.match(/[A-Za-z0-9:_[\]().,%#/-]+/g) || [];
      for (const token of classes) {
        const found = SPACING_PREFIX.exec(token);
        if (!found) continue;
        const raw = found[2];
        if (raw.startsWith('[')) {
          const px = toPx(raw.slice(1, -1));
          if (Number.isNaN(px)) continue;
          if (!scale.has(Math.round((px / 4) * 100) / 100)) {
            findings.push(finding(file.path, index + 1, 'arbitrary-spacing',
              `\`${token}\` is an arbitrary value; the scale has no ${px}px step`));
          }
          continue;
        }
        const step = parseFloat(raw);
        if (!scale.has(step)) {
          findings.push(finding(file.path, index + 1, 'off-scale-spacing',
            `\`${token}\` leaves the spacing scale (${spacing.join(', ')})`));
        }
      }
    });
  }
  return findings;
}

function finding(file, line, rule, message) {
  return {
    id: `${rule}:${file}:${line}`,
    rule,
    severity: 'P1',
    dimension: 'design',
    label: 'measured',
    confidence: 'high',
    evidence: { kind: 'code', file, line },
    message,
  };
}
