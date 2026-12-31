// The report: one stable schema, every grade tied to the measurement behind it,
// and a diff against the previous run.

export const SCHEMA = 'web-design-audit/1';
const WEIGHT = { P0: 40, P1: 15, P2: 5 };
const DIMENSIONS = ['design', 'content', 'ux', 'a11y', 'code', 'performance'];

export function gradeFor(dimension, findings) {
  const own = findings.filter((finding) => finding.dimension === dimension);
  const penalty = own.reduce((sum, finding) => sum + (WEIGHT[finding.severity] || 5), 0);
  const score = Math.max(0, 100 - penalty);
  const grade = score >= 90 ? 'A' : score >= 80 ? 'B' : score >= 70 ? 'C' : score >= 60 ? 'D' : 'F';
  return { dimension, grade, score, basis: `${own.length} finding(s) in ${dimension}, weighted ${penalty}`, findings: own.length };
}

export function buildReport({ meta, brief, checks, findings, skipped }) {
  const grades = DIMENSIONS.map((dimension) => gradeFor(dimension, findings));
  const judged = findings.filter((finding) => finding.label === 'judged').length;
  const estimated = findings.length ? judged / findings.length > 0.5 : false;
  const withEvidence = findings.filter((finding) => finding.evidence && (finding.evidence.file || finding.evidence.value !== undefined || finding.evidence.crop));
  return {
    schema: SCHEMA,
    generatedAt: new Date().toISOString(),
    repro: meta,
    brief,
    checks,
    findings,
    findingsWithoutEvidence: findings.length - withEvidence.length,
    grades,
    skipped,
    estimated,
    summary: `${findings.length} finding(s), ${checks.filter((c) => c.status === 'measured').length} check(s) measured, `
      + `${checks.filter((c) => c.status === 'skipped').length} skipped, grade `
      + grades.map((g) => `${g.dimension} ${g.grade}`).join(' ')
      + (checks.some((c) => c.status === 'skipped')
        ? ` (provisional: ${checks.filter((c) => c.status === 'skipped').length} check(s) did not run, so no grade here is a pass)`
        : ''),
  };
}

export function diffReports(previous, next) {
  if (!previous) return null;
  const key = (finding) => `${finding.rule}:${finding.evidence && finding.evidence.file}:${finding.evidence && finding.evidence.line}`;
  const before = new Map((previous.findings || []).map((finding) => [key(finding), finding]));
  const after = new Map((next.findings || []).map((finding) => [key(finding), finding]));
  const added = [...after.keys()].filter((k) => !before.has(k));
  const fixed = [...before.keys()].filter((k) => !after.has(k));
  return { previous: previous.generatedAt || null, added: added.length, fixed: fixed.length, unchanged: after.size - added.length };
}

// One line per rule, not per finding: the summary is what the model reads, so a
// rule that fired nine times costs one line and names its first location.
export function summaryLines(report, limit = 20) {
  const lines = [report.summary];
  const groups = new Map();
  for (const finding of report.findings) {
    const key = `${finding.severity} ${finding.rule}`;
    const group = groups.get(key) || { severity: finding.severity, rule: finding.rule, count: 0, first: finding };
    group.count += 1;
    if ((WEIGHT[finding.severity] || 0) > (WEIGHT[group.first.severity] || 0)) group.first = finding;
    groups.set(key, group);
  }
  const ordered = [...groups.values()].sort((a, b) => (WEIGHT[b.severity] || 0) - (WEIGHT[a.severity] || 0) || b.count - a.count);
  const room = Math.max(1, limit - 1 - (report.estimated ? 1 : 0) - report.skipped.length);
  for (const group of ordered.slice(0, room)) {
    const evidence = group.first.evidence || {};
    const where = evidence.file ? `${evidence.file}:${evidence.line}` : evidence.where || 'measured';
    const times = group.count > 1 ? ` x${group.count}` : '';
    lines.push(`${group.severity} ${group.rule}${times} ${where} ${group.first.message}`);
  }
  if (report.estimated) lines.push('the grade is an estimate: most findings are judged, not measured');
  for (const skipped of report.skipped) lines.push(`skipped ${skipped.check}: ${skipped.reason}`);
  return lines;
}
