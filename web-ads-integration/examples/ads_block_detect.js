// ads_block_detect.js - three techniques, two of them must agree, and a verdict
// that is never a guess.
// Copy to src/ads/ads_block_detect.js beside ads_core.js.
//
// Nothing here touches the DOM on import, so a server render imports it safely
// and decides nothing. The three probes are injected, which is what makes the
// rules testable: one signal does not gate, two do, the cache stops a second
// round of probing, and a probe that throws does not gate.
//
// references/ad-block-detection.md is the source for every fact in this file.

export const SIGNALS = ['bait', 'onerror', 'fetch'];

// The four policies, asked once at setup. Never chosen silently.
export const POLICIES = ['log', 'notice', 'gateAction', 'gateApp'];

// The default on web, with the reason in the reference: a blocker can answer a
// probe with a fake success, so the web signal is the weaker one.
export const DEFAULT_POLICY = 'notice';

// Two agreeing techniques decide. One is a hint, and a hint never gates.
export function decide(evidence) {
  const agreed = SIGNALS.filter((key) => evidence[key] === true).length;
  return agreed >= 2 ? 'blocked' : 'clear';
}

// A probe that rejects or times out is unobserved, not blocked.
function ask(probe, timeoutMs) {
  if (typeof probe !== 'function') return Promise.resolve(null);
  return new Promise((resolve) => {
    let settled = false;
    const timer = setTimeout(() => {
      if (settled) return;
      settled = true;
      resolve(null);
    }, timeoutMs);
    Promise.resolve()
      .then(probe)
      .then((value) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve(typeof value === 'boolean' ? value : null);
      })
      .catch(() => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve(null);
      });
  });
}

export function createBlockDetector(options) {
  const opts = options || {};
  const probes = opts.probes || {};
  const policy = POLICIES.includes(opts.policy) ? opts.policy : DEFAULT_POLICY;
  const cacheTtl = typeof opts.cacheTtl === 'number' ? opts.cacheTtl : 45000;
  const probeTimeout = typeof opts.probeTimeout === 'number' ? opts.probeTimeout : 3000;
  const now = typeof opts.now === 'function' ? opts.now : () => Date.now();
  const log = typeof opts.log === 'function' ? opts.log : () => {};

  let cached = null;
  let at = 0;
  let last = null;

  async function gather() {
    const evidence = {};
    for (const key of SIGNALS) {
      evidence[key] = await ask(probes[key], probeTimeout);
    }
    return evidence;
  }

  async function check(input) {
    const force = Boolean(input && input.force);
    if (!force && cached !== null && now() - at < cacheTtl) return cached;
    const evidence = await gather();
    last = evidence;
    const verdict = decide(evidence);
    cached = verdict;
    at = now();
    const agreed = SIGNALS.filter((key) => evidence[key] === true);
    const silent = SIGNALS.filter((key) => evidence[key] !== true);
    log('block', verdict, 'agreed: ' + (agreed.join(',') || 'none'), 'silent: ' + (silent.join(',') || 'none'));
    return verdict;
  }

  // A clear verdict always proceeds. A blocked one proceeds unless the policy
  // gates, which is what keeps policies 1 and 2 additive.
  async function allows(input) {
    const verdict = await check(input);
    if (verdict === 'clear') return true;
    return policy === 'log' || policy === 'notice';
  }

  function reset() {
    cached = null;
    at = 0;
    last = null;
  }

  return {
    policy,
    cacheTtl,
    probeTimeout,
    check,
    allows,
    reset,
    evidence: () => last,
  };
}
