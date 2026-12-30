// The token file's own audit: the scales, the colour roles, the pairs in both
// themes, the orphans, and the same value wearing two names.

function channel(value) {
  const v = value / 255;
  return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
}

export function toRgb(hex) {
  const text = String(hex).trim().replace('#', '');
  const full = text.length === 3 ? text.split('').map((c) => c + c).join('') : text;
  if (!/^[0-9a-fA-F]{6}$/.test(full)) return null;
  return [0, 2, 4].map((i) => parseInt(full.slice(i, i + 2), 16));
}

export function luminance(hex) {
  const rgb = toRgb(hex);
  if (!rgb) return null;
  return 0.2126 * channel(rgb[0]) + 0.7152 * channel(rgb[1]) + 0.0722 * channel(rgb[2]);
}

export function contrast(a, b) {
  const la = luminance(a);
  const lb = luminance(b);
  if (la === null || lb === null) return null;
  const [light, dark] = la > lb ? [la, lb] : [lb, la];
  return Math.round(((light + 0.05) / (dark + 0.05)) * 100) / 100;
}

function px(value) {
  const text = String(value).trim();
  if (text.endsWith('rem')) return parseFloat(text) * 16;
  if (text.endsWith('px')) return parseFloat(text);
  const n = parseFloat(text);
  return Number.isNaN(n) ? null : n;
}

function push(findings, rule, severity, dimension, message, evidence) {
  findings.push({
    id: `${rule}:${evidence.where}`,
    rule,
    severity,
    dimension,
    label: 'measured',
    confidence: 'high',
    evidence,
    message,
  });
}

// tokens: { colors: {name: value}, space: {name: value}, radius: {name: value},
// fonts: {...}, pairs: [[fgName, bgName], ...] }
export function auditTokens(tokens, sourceText = '') {
  const findings = [];
  const colors = tokens.colors || {};
  const pairs = tokens.pairs || Object.keys(colors)
    .filter((name) => /^on[A-Z]/.test(name))
    .map((name) => [name, name.replace(/^on/, '').replace(/^([A-Z])/, (c) => c.toLowerCase())]);

  for (const [fg, bg] of pairs) {
    const ratio = contrast(colors[fg], colors[bg]);
    if (ratio === null) {
      push(findings, 'pair-unresolved', 'P1', 'a11y', `${fg} or ${bg} is not a readable colour`, { kind: 'measure', where: `${fg}/${bg}` });
      continue;
    }
    if (ratio < 4.5) {
      push(findings, 'pair-contrast', ratio < 3 ? 'P0' : 'P1', 'a11y',
        `${fg} on ${bg} measures ${ratio}:1, under WCAG AA 4.5:1`,
        { kind: 'measure', where: `${fg}/${bg}`, value: ratio });
    }
  }

  const spacingValues = Object.entries(tokens.space || {});
  for (const [name, value] of spacingValues) {
    const size = px(value);
    if (size === null) continue;
    if (size % 4 !== 0) {
      push(findings, 'spacing-off-grid', 'P1', 'design', `space.${name} is ${size}px, off the 4px grid`, { kind: 'measure', where: `space.${name}`, value: size });
    }
  }

  const radii = new Set(Object.values(tokens.radius || {}).map((v) => px(v)).filter((v) => v !== null));
  if (radii.size > 5) {
    push(findings, 'radius-scale', 'P2', 'design', `${radii.size} distinct radii; a scale of three or four is enough`, { kind: 'measure', where: 'radius', value: radii.size });
  }

  const seen = new Map();
  for (const [name, value] of Object.entries(colors)) {
    const key = String(value).toLowerCase();
    if (seen.has(key)) {
      push(findings, 'duplicate-colour', 'P2', 'design', `colors.${name} repeats colors.${seen.get(key)} (${value})`, { kind: 'measure', where: `colors.${name}` });
    } else {
      seen.set(key, name);
    }
  }

  if (sourceText) {
    for (const name of Object.keys(colors)) {
      const used = new RegExp(`(^|[^\\w-])${name}([^\\w-]|$)`, 'i').test(sourceText);
      if (!used) push(findings, 'orphan-token', 'P2', 'design', `colors.${name} is declared and never used`, { kind: 'code', where: `colors.${name}`, file: 'tokens' });
    }
  }

  for (const role of ['surface', 'text', 'danger', 'outline']) {
    if (!colors[role] && !colors[role.replace(/^./, (c) => `on${c.toUpperCase()}`)]) {
      push(findings, 'missing-role', 'P1', 'design', `no ${role} colour role`, { kind: 'code', where: `colors.${role}` });
    }
  }
  return findings;
}
