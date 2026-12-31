#!/usr/bin/env node
// wp_bridge.mjs - the hands. A long-lived browser, one HTTP call per command.
//
//   node wp_bridge.mjs --serve     start the browser and listen on 127.0.0.1:0
//   node wp_bridge.mjs             one request on stdin, one reply on stdout
//
// Request:  {cmd, url, mode, cdp, profile, viewport, locale, selector, text,
//            key, modifiers, by, to, path, full, timeout, settle, project}
// Reply:    {ok:true, url, title, elements:[...], ...} or {ok:false, error}.
//
// The refs, the diff, the recording and the generated tests all live in
// web_pilot.py; this file only touches the browser and never keeps state of
// its own beyond the open page.

import http from 'node:http';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

// ---------------------------------------------------------------- playwright

async function loadPlaywright(project) {
  const anchors = [];
  if (project) anchors.push(path.join(project, 'noop.js'));
  anchors.push(path.join(process.cwd(), 'noop.js'));
  anchors.push(path.join(path.dirname(new URL(import.meta.url).pathname), 'noop.js'));
  for (const anchor of anchors) {
    try {
      const req = createRequire(anchor);
      const resolved = req.resolve('playwright');
      const mod = await import(pathToFileURL(resolved).href);
      return mod.chromium ? mod : (mod.default || mod);
    } catch (e) { /* try the next anchor */ }
  }
  try {
    const mod = await import('playwright');
    if (mod.chromium) return mod;
    if (mod.default && mod.default.chromium) return mod.default;
  } catch (e) { /* fall through */ }
  throw new Error('Playwright not found. Run `npm install -D playwright && npx playwright install chromium` in the project.');
}

// ------------------------------------------------------------------- page

let held = { context: null, page: null, key: '' };

async function openPage(req) {
  const { chromium } = await loadPlaywright(req.project);
  const viewport = req.viewport || { width: 1280, height: 800 };
  const headless = req.mode !== 'headed';
  const key = [req.cdp || '', req.profile || '', headless ? 'h' : 'v'].join('|');
  if (held.context && held.key === key) {
    const page = held.page && !held.page.isClosed() ? held.page : await held.context.newPage();
    held.page = page;
    return page;
  }
  if (held.context) await closeHeld();
  if (req.cdp) {
    const browser = await chromium.connectOverCDP(req.cdp);
    const context = browser.contexts()[0] || await browser.newContext({ viewport });
    held = { context, page: context.pages()[0] || await context.newPage(), key, browser };
  } else {
    const profile = req.profile || path.join(process.cwd(), '.web-pilot', 'profile');
    fs.mkdirSync(profile, { recursive: true });
    const options = {
      headless, viewport, locale: req.locale || 'en-US',
      args: ['--disable-dev-shm-usage', '--hide-scrollbars'],
    };
    // A Chrome already on the machine is a browser. The downloaded Chromium is one
    // way to have one, not the only one, and a box with Chrome installed should not
    // stop with "Executable doesn't exist".
    if (process.env.CHROME_PATH) options.executablePath = process.env.CHROME_PATH;
    let context;
    try {
      context = await chromium.launchPersistentContext(profile, options);
    } catch (error) {
      if (options.executablePath) throw error;
      context = await chromium.launchPersistentContext(profile, { ...options, channel: 'chrome' });
    }
    held = { context, page: context.pages()[0] || await context.newPage(), key };
  }
  return held.page;
}

async function closeHeld() {
  if (!held.context) return;
  if (!held.browser) await held.context.close().catch(() => {});
  held = { context: null, page: null, key: '' };
}

const COLLECT = () => {
  const CTRL = [
    'a[href]', 'button', 'input:not([type="hidden"])', 'select', 'textarea',
    'summary', '[role]', '[contenteditable=""]', '[contenteditable="true"]',
    '[onclick]', '[tabindex]:not([tabindex="-1"])',
  ].join(',');
  const TEXTY = 'h1,h2,h3,h4,h5,h6,[role="heading"],[role="alert"],[role="status"],[aria-live]';
  const ROLE = {
    a: 'link', button: 'button', input: 'input', select: 'combobox',
    textarea: 'textbox', summary: 'summary', h1: 'heading', h2: 'heading',
    h3: 'heading', h4: 'heading', h5: 'heading', h6: 'heading',
  };
  const clean = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const txt = (el) => clean(el.innerText || el.textContent || '');

  function nameOf(el) {
    const aria = clean(el.getAttribute('aria-label'));
    if (aria) return aria;
    const by = el.getAttribute('aria-labelledby');
    if (by) {
      const parts = by.split(/\s+/)
        .map((id) => document.getElementById(id))
        .filter(Boolean).map((n) => txt(n)).filter(Boolean);
      if (parts.length) return clean(parts.join(' '));
    }
    if (el.labels && el.labels.length) {
      const t = clean(Array.from(el.labels).map((l) => txt(l)).join(' '));
      if (t) return t;
    }
    const wrap = el.closest('label');
    if (wrap && wrap !== el) {
      const t = txt(wrap);
      if (t) return t;
    }
    for (const attr of ['placeholder', 'alt', 'title', 'name']) {
      const v = clean(el.getAttribute(attr));
      if (v) return v;
    }
    if (el.tagName === 'INPUT' && /^(submit|button|reset)$/i.test(el.type)) {
      const v = clean(el.value);
      if (v) return v;
    }
    const own = txt(el);
    if (own) return own.slice(0, 80);
    const v = clean(el.value);
    return v ? v.slice(0, 80) : '';
  }

  function visible(el) {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return false;
    const s = getComputedStyle(el);
    if (s.visibility === 'hidden' || s.display === 'none') return false;
    if (Number(s.opacity) === 0) return false;
    return true;
  }

  function insideControl(el) {
    let p = el.parentElement;
    while (p) {
      if (p.matches && p.matches(CTRL)) return true;
      p = p.parentElement;
    }
    return false;
  }

  const nodes = Array.from(document.querySelectorAll(CTRL + ',' + TEXTY));
  const out = [];
  const seen = new Set();
  for (const el of nodes) {
    if (!visible(el)) continue;
    const isCtrl = el.matches(CTRL);
    const isText = !isCtrl && el.matches(TEXTY);
    if (!isCtrl && !isText) continue;
    if (isCtrl && insideControl(el)) continue;
    const rect = el.getBoundingClientRect();
    const tag = el.tagName.toLowerCase();
    const role = clean(el.getAttribute('role')) || ROLE[tag] || tag;
    const name = nameOf(el);
    if (!name && !isCtrl) continue;
    const testid = clean(el.getAttribute('data-testid') || el.getAttribute('data-test')
      || el.getAttribute('data-cy') || el.getAttribute('data-qa'));
    const id = clean(el.id);
    const kind = isText ? 'text' : 'control';
    const type = tag === 'input' ? clean(el.getAttribute('type') || 'text') : '';
    const value = tag === 'input' || tag === 'textarea' ? String(el.value || '') : '';
    const sig = [kind, testid ? 't:' + testid : '', id ? 'i:' + id : '',
      role, type, name].join('|');
    if (seen.has(sig)) continue;
    seen.add(sig);
    out.push({
      kind, tag, role, name, testid, id, type,
      value: value.slice(0, 120),
      disabled: !!(el.disabled || el.getAttribute('aria-disabled') === 'true'),
      checked: el.checked === undefined ? null : !!el.checked,
      expanded: el.getAttribute('aria-expanded'),
      level: /^h[1-6]$/.test(tag) ? Number(tag[1]) : null,
      x: Math.round(rect.left), y: Math.round(rect.top),
      w: Math.round(rect.width), h: Math.round(rect.height),
      in_view: rect.bottom > 0 && rect.top < innerHeight
        && rect.right > 0 && rect.left < innerWidth,
    });
  }
  return { url: location.href, title: document.title, elements: out };
};

async function settle(page, budget) {
  await page.waitForLoadState('domcontentloaded').catch(() => {});
  const end = Date.now() + Math.max(200, Math.min(budget || 1200, 3000));
  let last = -1;
  let stable = 0;
  while (Date.now() < end) {
    const n = await page.evaluate(() => document.querySelectorAll('*').length
      + (document.body ? document.body.innerText.length : 0)).catch(() => -1);
    if (n === last) {
      stable += 1;
      if (stable >= 2) break;
    } else {
      stable = 0;
      last = n;
    }
    await page.waitForTimeout(80);
  }
  await page.evaluate(() => Promise.race([
    Promise.all(document.getAnimations().map((a) => a.finished.catch(() => {}))),
    new Promise((r) => setTimeout(r, 400)),
  ])).catch(() => {});
}

function locator(page, sel) {
  if (!sel) return null;
  if (sel.testid) return page.getByTestId(sel.testid).first();
  if (sel.id) return page.locator('[id="' + String(sel.id).replace(/"/g, '\\"') + '"]').first();
  if (sel.role) {
    const opts = sel.name ? { name: sel.name, exact: sel.exact !== false } : {};
    return page.getByRole(sel.role, opts).first();
  }
  if (sel.label) return page.getByLabel(sel.label, { exact: sel.exact !== false }).first();
  if (sel.placeholder) return page.getByPlaceholder(sel.placeholder).first();
  if (sel.text) return page.getByText(sel.text, { exact: sel.exact !== false }).first();
  return null;
}

// ----------------------------------------------------------------- commands

async function run(req) {
  const cmd = req.cmd || 'snap';
  const page = await openPage(req);
  page.setDefaultTimeout(req.timeout ? req.timeout * 1000 : 30000);
  const base = req.url || '';
  if (base && page.url() === 'about:blank' && cmd !== 'open') {
    await page.goto(base, { waitUntil: 'domcontentloaded' });
  }
  const sel = req.selector || null;

  if (cmd === 'wait') {
    if (req.text) await page.getByText(req.text, { exact: false }).first().waitFor({ state: 'visible' });
    if (req.sel) await page.locator(req.sel).first().waitFor({ state: 'visible' });
  } else if (cmd === 'click') {
    if (sel && sel.x !== undefined) await page.mouse.click(sel.x, sel.y);
    else {
      const l = locator(page, sel);
      if (!l) throw new Error('no selector for the click');
      await l.click();
    }
  } else if (cmd === 'type') {
    const l = locator(page, sel);
    if (sel && sel.x !== undefined) await page.mouse.click(sel.x, sel.y);
    else if (!l) throw new Error('no selector for the field');
    else await l.fill(req.text || '');
    if (req.submit) await page.keyboard.press('Enter');
  } else if (cmd === 'key') {
    await page.keyboard.press([...(req.modifiers || []), req.key].join('+'));
  } else if (cmd === 'scroll') {
    if (sel) {
      const l = locator(page, sel);
      if (l) await l.scrollIntoViewIfNeeded();
    } else {
      await page.mouse.move(600, 400);
      await page.mouse.wheel(0, req.by || 500);
    }
  } else if (cmd === 'open') {
    await page.goto(req.to || req.url, { waitUntil: 'domcontentloaded' });
  } else if (cmd === 'shot') {
    await settle(page, req.settle);
    const out = req.path || 'shot.png';
    fs.mkdirSync(path.dirname(out), { recursive: true });
    await page.screenshot({ path: out, fullPage: !!req.full });
    const size = await page.evaluate(() => ({
      width: document.documentElement.clientWidth,
      height: document.documentElement.clientHeight,
      full: document.documentElement.scrollHeight,
    }));
    return { ok: true, path: out, ...size, url: page.url() };
  } else if (cmd === 'goto-if-needed') {
    const base = req.url || '';
    if (base && !page.url().startsWith(base)) {
      await page.goto(base, { waitUntil: 'domcontentloaded' });
    }
  } else if (cmd !== 'snap') {
    throw new Error('unknown bridge command: ' + cmd);
  }

  await settle(page, req.settle);
  const got = await page.evaluate(COLLECT);
  return { ok: true, url: got.url, title: got.title, elements: got.elements };
}

async function guarded(req) {
  try {
    return await run(req);
  } catch (e) {
    const msg = String((e && e.message) || e).split('\n')[0].slice(0, 300);
    return { ok: false, error: msg };
  }
}

// -------------------------------------------------------------------- serve

function readBody(req) {
  return new Promise((resolve) => {
    let buf = '';
    req.setEncoding('utf8');
    req.on('data', (c) => { buf += c; });
    req.on('end', () => resolve(buf));
    req.on('error', () => resolve(buf));
  });
}

async function serve() {
  const server = http.createServer(async (req, res) => {
    const send = (obj) => {
      const body = JSON.stringify(obj);
      res.writeHead(200, { 'content-type': 'application/json', 'content-length': Buffer.byteLength(body) });
      res.end(body);
    };
    if (req.method === 'GET' && req.url === '/ping') return send({ ok: true, pid: process.pid });
    if (req.method === 'GET' && req.url === '/stop') {
      send({ ok: true });
      await closeHeld();
      setTimeout(() => process.exit(0), 50);
      return undefined;
    }
    if (req.method !== 'POST') return send({ ok: false, error: 'POST /cmd only' });
    let doc = {};
    try { doc = JSON.parse((await readBody(req)) || '{}'); } catch (e) {
      return send({ ok: false, error: 'bad JSON: ' + String(e.message).slice(0, 120) });
    }
    return send(await guarded(doc));
  });
  server.listen(0, '127.0.0.1', () => {
    const port = server.address().port;
    process.stdout.write(JSON.stringify({ ok: true, port, pid: process.pid }) + '\n');
  });
  const bye = async () => { await closeHeld(); process.exit(0); };
  process.on('SIGTERM', bye);
  process.on('SIGINT', bye);
}

// ------------------------------------------------------------------ one-shot

async function oneShot() {
  const body = await new Promise((resolve) => {
    let buf = '';
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', (c) => { buf += c; });
    process.stdin.on('end', () => resolve(buf));
    process.stdin.on('error', () => resolve(buf));
  });
  let req = {};
  try { req = JSON.parse(body || '{}'); } catch (e) {
    process.stdout.write(JSON.stringify({ ok: false, error: 'bad JSON' }) + '\n');
    return;
  }
  const out = await guarded(req);
  process.stdout.write(JSON.stringify(out) + '\n');
  await closeHeld();
}

if (process.argv.includes('--serve')) await serve();
else await oneShot();
