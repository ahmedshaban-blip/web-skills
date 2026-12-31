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
const START = '// Resolve as soon as the DOM stops changing';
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

const code = source.slice(start, end) + '\nexport { waitForDomStable, waitForReady, pixelHash };\n';
const mod = await import('data:text/javascript,' + encodeURIComponent(code));

const results = [];
const check = (name, ok, detail = '') => results.push(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ' :: ' + detail : ''}`);
const page = { evaluate: (fn, arg) => fn(arg) };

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
// A still viewport: the same bytes every sample.
const still = { evaluate: (fn, arg) => fn(arg), waitForLoadState: async () => {},
  screenshot: async () => Buffer.from('same-frame-bytes') };
// A viewport that never stops moving: different bytes every sample.
let tick = 0;
const moving = { evaluate: (fn, arg) => fn(arg), waitForLoadState: async () => {},
  screenshot: async () => Buffer.from('frame-' + (tick += 1)) };
const busyNet = { evaluate: (fn, arg) => fn(arg), waitForLoadState: async () => { throw new Error('timeout'); },
  screenshot: async () => Buffer.from('same-frame-bytes') };
t0 = Date.now();
const ready = await mod.waitForReady(still, { loadTimeoutMs: 1500, domQuietMs: 150 }, 'light/desktop');
const stillMs = Date.now() - t0;
t0 = Date.now();
const ready2 = await mod.waitForReady(busyNet, { loadTimeoutMs: 1500, domQuietMs: 150 }, 'dark/mobile');
const busyNetMs = Date.now() - t0;
t0 = Date.now();
const ready3 = await mod.waitForReady(moving, { loadTimeoutMs: 5000, domQuietMs: 150, settleCeilingMs: 600 }, 'light/mobile');
const movingMs = Date.now() - t0;
console.log = realLog;

check('ready when network idle and the DOM is stable', ready === true);
check('the ready line names the capture and the wait',
  logs.some((l) => l.includes('page ready : light/desktop') && l.includes('network idle + DOM quiet')), logs[0]);
check('a still page settles well under the ceiling', stillMs < 1500, `${stillMs}ms`);
check('a busy network with still pixels is still ready', ready2 === true);
check('and the line says which part was busy',
  logs.some((l) => l.includes('network still busy, pixels stable')), logs[1]);
check('a page that never stops moving is not ready', ready3 === false);
check('it says the page is animating, not that the edit was missed',
  logs.some((l) => l.includes('still animating after') && l.includes('captured anyway')), logs[2]);
check('and it stops at its own ceiling, not the load timeout', movingMs < 2000, `${movingMs}ms`);
check('pixelHash is stable for the same bytes', mod.pixelHash(Buffer.from('abc')) === mod.pixelHash(Buffer.from('abc')));
check('pixelHash changes with the bytes', mod.pixelHash(Buffer.from('abc')) !== mod.pixelHash(Buffer.from('abd')));

console.log(results.join('\n'));
process.exit(results.some((r) => r.startsWith('FAIL')) ? 1 : 0);
