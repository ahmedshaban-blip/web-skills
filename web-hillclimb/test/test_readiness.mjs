// Runs the readiness helpers that ship inside scripts/hillclimb.py, with a fake page and a fake
// MutationObserver, so the timing rules are exercised without Playwright or a browser.
//
//   node test/test_readiness.mjs
//
// The helpers live in the embedded Playwright script, so they are sliced out of hillclimb.py between
// two markers. If a marker moves, this test fails loudly instead of silently checking nothing.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const source = fs.readFileSync(path.join(here, '..', 'scripts', 'hillclimb.py'), 'utf8');
const START = '// A short, stable fingerprint';
const END = '// Pause the page, take the frame';
const start = source.indexOf(START);
const end = source.indexOf(END);
if (start < 0 || end < 0 || end <= start) {
  console.error('FAIL could not find the readiness helpers in scripts/hillclimb.py');
  process.exit(1);
}

const observers = [];
class FakeMutationObserver {
  constructor(cb) { this.cb = cb; observers.push(this); }
  observe() {}
  disconnect() { this.disconnected = true; }
}
globalThis.MutationObserver = FakeMutationObserver;
globalThis.document = { documentElement: {} };

const code = source.slice(start, end) + '\nexport { domFingerprint, waitForDomStable, waitForReady };\n';
const mod = await import('data:text/javascript,' + encodeURIComponent(code));

const results = [];
const check = (name, ok, detail = '') => results.push(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ' :: ' + detail : ''}`);
const page = { evaluate: (fn, arg) => fn(arg) };

const a = mod.domFingerprint({ sig: ['button|1,2,3x4'], labels: ['Save'] });
const b = mod.domFingerprint({ sig: ['button|1,2,3x4'], labels: ['Save'] });
const c = mod.domFingerprint({ sig: ['button|1,2,3x4'], labels: ['Cancel'] });
check('fingerprint is deterministic', a === b, a);
check('fingerprint changes with the labels', a !== c);
check('fingerprint is eight hex characters', /^[0-9a-f]{8}$/.test(a), a);

let t0 = Date.now();
let stable = await mod.waitForDomStable(page, 1500, 200);
let dt = Date.now() - t0;
check('a quiet DOM settles true', stable === true);
check('it settles at the quiet window, not the deadline', dt >= 180 && dt < 900, `${dt}ms`);

const busy = setInterval(() => { for (const o of observers) if (!o.disconnected) o.cb(); }, 40);
t0 = Date.now();
stable = await mod.waitForDomStable(page, 700, 200);
dt = Date.now() - t0;
clearInterval(busy);
check('a DOM that keeps changing settles false', stable === false);
check('it waits until the deadline to say so', dt >= 650, `${dt}ms`);

const logs = [];
const realLog = console.log;
console.log = (m) => logs.push(String(m));
const readyPage = { evaluate: (fn, arg) => fn(arg), waitForLoadState: async () => {} };
const ready = await mod.waitForReady(readyPage, { loadTimeoutMs: 1500, domQuietMs: 150 }, 'light/desktop');
const slowPage = { evaluate: (fn, arg) => fn(arg), waitForLoadState: async () => { throw new Error('timeout'); } };
const ready2 = await mod.waitForReady(slowPage, { loadTimeoutMs: 500, domQuietMs: 150 }, 'dark/mobile');
console.log = realLog;

check('ready when network idle and the DOM is stable', ready === true);
check('the ready line names the capture and the wait',
  logs.some((l) => l.includes('page ready : light/desktop') && l.includes('network idle + DOM stable')), logs[0]);
check('not ready when the network never idles', ready2 === false);
check('the give-up line says why', logs.some((l) => l.includes('gave up after') && l.includes('network never went idle')), logs[1]);

console.log(results.join('\n'));
process.exit(results.some((r) => r.startsWith('FAIL')) ? 1 : 0);
