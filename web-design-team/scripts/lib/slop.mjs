// The source-level slop scan. It produces tells, never a verdict: the Design
// Critic judges them against the brief. Each finding carries file and line.

const RULES = [
  {
    id: 'hex-literal',
    severity: 'P0',
    dimension: 'design',
    test: /#[0-9a-fA-F]{3,8}\b/,
    skip: (line) => /^\s*(--[a-z-]+:|"?\$?[a-z-]+"?\s*:)/i.test(line) && /--/.test(line),
    message: 'a colour written as a hex literal instead of a token',
  },
  {
    id: 'arbitrary-tailwind',
    severity: 'P0',
    dimension: 'design',
    test: /\[[^\]]*#[0-9a-fA-F]{3,8}\]|\[-?\d+(\.\d+)?(px|rem|em)\]/,
    message: 'an arbitrary Tailwind value instead of a scale step',
  },
  {
    id: 'default-inter',
    severity: 'P0',
    dimension: 'design',
    test: /font-family:\s*['"]?Inter\b|font-\[Inter\]|next\/font\/google[^\n]*Inter/,
    message: 'Inter as the font, the default every generated page reaches for',
  },
  {
    id: 'gradient',
    severity: 'P0',
    dimension: 'design',
    test: /linear-gradient|radial-gradient|conic-gradient|bg-gradient-to-/,
    message: 'a gradient; on a CTA or a headline it is a first-degree tell',
  },
  {
    id: 'glow-shadow',
    severity: 'P1',
    dimension: 'design',
    test: /box-shadow:[^;]*rgba?\((?!\s*0\s*,\s*0\s*,\s*0)|shadow-\[0_0_/,
    message: 'a coloured glow shadow',
  },
  {
    id: 'eyebrow-caps',
    severity: 'P1',
    dimension: 'design',
    test: /text-transform:\s*uppercase|uppercase\s+tracking-(wide|widest)|tracking-\[0\.\d+em\][^\n]*uppercase/,
    message: 'an ALL-CAPS eyebrow label',
  },
  {
    id: 'monospace-label',
    severity: 'P1',
    dimension: 'design',
    test: /font-mono|font-family:\s*['"]?(ui-)?monospace/,
    message: 'monospace used as a decorative label style',
  },
  {
    id: 'glassmorphism',
    severity: 'P0',
    dimension: 'design',
    test: /backdrop-filter|backdrop-blur/,
    message: 'glassmorphism',
  },
  {
    id: 'button-arrow',
    severity: 'P2',
    dimension: 'design',
    test: /<button[^>]*>[^<]*(→|->|›)|>\s*(Continue|Get started|Learn more)[^<]*(→|->|›)/,
    message: 'an arrow appended to the button text',
  },
  {
    id: 'dots-between-words',
    severity: 'P2',
    dimension: 'design',
    test: /·/,
    message: 'a middle dot between words in a meta line',
  },
  {
    id: 'emoji-as-icon',
    severity: 'P1',
    dimension: 'design',
    test: /<span[^>]*>\s*(🚀|✨|🎯|🔥|💡|✅|⚡)/,
    message: 'an emoji standing in for an icon',
  },
  {
    id: 'lorem',
    severity: 'P0',
    dimension: 'content',
    test: /lorem ipsum/i,
    message: 'placeholder copy instead of real content',
  },
  {
    id: 'fake-window-chrome',
    severity: 'P2',
    dimension: 'design',
    test: /window-controls|traffic-light|fake-browser|titlebar-dots/,
    message: 'fake window chrome around a block',
  },
];

const SOURCE = /\.(html?|css|scss|jsx?|tsx?|vue|svelte)$/i;

export function scanSource(files) {
  const findings = [];
  for (const file of files) {
    if (!SOURCE.test(file.path)) continue;
    const lines = String(file.text).split('\n');
    lines.forEach((line, index) => {
      for (const rule of RULES) {
        if (!rule.test.test(line)) continue;
        if (rule.skip && rule.skip(line)) continue;
        findings.push({
          id: `${rule.id}:${file.path}:${index + 1}`,
          rule: rule.id,
          severity: rule.severity,
          dimension: rule.dimension,
          label: 'measured',
          confidence: 'high',
          evidence: { kind: 'code', file: file.path, line: index + 1 },
          message: rule.message,
        });
      }
    });
  }
  return findings;
}

export const RULE_IDS = RULES.map((rule) => rule.id);
