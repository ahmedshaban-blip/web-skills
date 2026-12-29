// The ad-block gate: two techniques decide, one never does, the cache holds, and
// a probe that throws does not gate.
import assert from 'node:assert/strict';
import { mkdtempSync, cpSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const source = new URL('../../examples/', import.meta.url);
const ok = (line) => console.log('ok  ' + line);

function workspace() {
  const dir = mkdtempSync(join(tmpdir(), 'ads-block-'));
  cpSync(source, dir, { recursive: true });
  writeFileSync(join(dir, 'package.json'), JSON.stringify({ type: 'module' }));
  return (name) => import(pathToFileURL(join(dir, name)).href);
}

// Three probes that answer on demand and count how often they are asked.
function counters(answer) {
  const calls = { bait: 0, onerror: 0, fetch: 0 };
  const probes = {
    bait: async () => {
      calls.bait += 1;
      return answer.bait;
    },
    onerror: async () => {
      calls.onerror += 1;
      return answer.onerror;
    },
    fetch: async () => {
      calls.fetch += 1;
      return answer.fetch;
    },
  };
  return { calls, probes };
}

const load = workspace();
const mod = await load('ads_block_detect.js');

// A0: importing the module decides nothing and probes nothing.
{
  assert.equal(typeof mod.createBlockDetector, 'function');
  assert.equal(mod.DEFAULT_POLICY, 'notice', 'the web default is the notice');
  assert.deepEqual(mod.POLICIES, ['log', 'notice', 'gateAction', 'gateApp']);
  ok('A0: importing decides nothing and the default policy is the notice');
}

// A1: one signal is a hint. It never gates, whatever the policy is.
{
  const { calls, probes } = counters({ bait: true, onerror: false, fetch: false });
  const detector = mod.createBlockDetector({ probes, policy: 'gateAction' });
  assert.equal(await detector.check(), 'clear', 'one signal gated');
  assert.equal(await detector.allows(), true, 'one signal stopped the page');
  assert.equal(calls.bait, 1);
  ok('A1: one signal does not gate');
}

// A2: two agreeing signals decide, and the gated policy acts on it.
{
  const { probes } = counters({ bait: true, onerror: true, fetch: false });
  const detector = mod.createBlockDetector({ probes, policy: 'gateAction' });
  assert.equal(await detector.check(), 'blocked');
  assert.equal(await detector.allows(), false, 'two signals did not gate');
  ok('A2: two signals gate the gated policy');
}

// A3: the cache holds the verdict, so a second check inside the window probes
// nothing. force is the retry button, and it probes again.
{
  const { calls, probes } = counters({ bait: true, onerror: true, fetch: false });
  let clock = 1000;
  const detector = mod.createBlockDetector({ probes, now: () => clock });
  await detector.check();
  clock += 1000;
  await detector.check();
  assert.equal(calls.bait, 1, 'the cache did not stop a second probe');
  assert.equal(calls.onerror, 1);
  assert.equal(calls.fetch, 1);
  clock += 60000;
  await detector.check();
  assert.equal(calls.bait, 2, 'an expired cache did not probe again');
  await detector.check({ force: true });
  assert.equal(calls.bait, 3, 'force did not probe again');
  ok('A3: the cache stops a repeat probe, expiry and force do not');
}

// A4: a probe that throws is unobserved. One good signal plus one throw is not
// a decision, so the page carries on.
{
  const probes = {
    bait: async () => true,
    onerror: async () => {
      throw new Error('probe blew up');
    },
    fetch: async () => {
      throw new Error('probe blew up');
    },
  };
  const detector = mod.createBlockDetector({ probes, policy: 'gateAction' });
  assert.equal(await detector.check(), 'clear', 'a thrown probe gated');
  assert.equal(await detector.allows(), true, 'a thrown probe stopped the page');
  ok('A4: a thrown detector does not gate');
}

// A5: a probe that never answers times out as unobserved, not as blocked.
{
  const probes = {
    bait: async () => true,
    onerror: () => new Promise(() => {}),
    fetch: async () => false,
  };
  const detector = mod.createBlockDetector({ probes, policy: 'gateAction', probeTimeout: 25 });
  assert.equal(await detector.check(), 'clear', 'a hung probe gated');
  ok('A5: a hung probe times out as unobserved');
}

// A6: policies 1 and 2 never gate, even on a blocked verdict.
{
  for (const policy of ['log', 'notice']) {
    const { probes } = counters({ bait: true, onerror: true, fetch: true });
    const detector = mod.createBlockDetector({ probes, policy });
    assert.equal(await detector.check(), 'blocked');
    assert.equal(await detector.allows(), true, policy + ' gated the page');
  }
  ok('A6: log and notice never gate');
}

// A7: the log names which technique fired and which stayed silent, and only the
// decision is logged once per check.
{
  const lines = [];
  const { probes } = counters({ bait: true, onerror: false, fetch: true });
  const detector = mod.createBlockDetector({ probes, log: (...args) => lines.push(args.join(' ')) });
  await detector.check();
  assert.equal(lines.length, 1, 'one line per check');
  assert.match(lines[0], /blocked/);
  assert.match(lines[0], /agreed: bait,fetch/);
  assert.match(lines[0], /silent: onerror/);
  ok('A7: the log says which signal fired and which did not');
}

console.log('smoke: the ad-block gate');
