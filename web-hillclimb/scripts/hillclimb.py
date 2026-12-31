#!/usr/bin/env python3
"""hillclimb.py - screenshot-based web UI hillclimb for any frontend framework (React, Next.js, Vue, Svelte, vanilla HTML/CSS/JS, etc.).

Subcommands
  plan         <run-dir> [--url URL] [--screen NAME] [--criteria a,b,c] [--viewports desktop,mobile] [--themes light,dark]
  discover     <run-dir> [--url URL] [--viewport desktop] [--limit N] [--dom-file PATH]
  state        <run-dir> <list|add|remove|clear> [...]
  shots        <run-dir> <label> [--url URL] [--viewports desktop,mobile] [--themes ...] [--full-page]
  size         <image> [max-side]                     downscale an image for upload
  brief        <run-dir> <label> [--compare OLD] [--no-clip] [--strict-delta|--all-states]
  save         <run-dir> <label> [reply] [--compare OLD] [--clip]
  diff         <run-dir> <kept-round> <new-round> [--fast]
  start        <run-dir> [...]                        capture + prompt: round 0 scores, rounds >= 1 blind A/B; --label final reuses last kept
  finish       <run-dir> <label> [reply] [--clip] [--compare [REPLY]] [--skeptic REPLY] [--api ...]
  settle       <run-dir> [decision] [--list|--clear]  record settled design decisions
  preflight    <web-path> [--strict]                  0-token static web UI check
  lint         <run-dir> [--path src] [--strict]      free web design lint; writes lint.json before judging
  logs         <run-dir> [--round N]
  compare-html <run-dir> [label] [--kept N] [--summary] [--all-rounds] [--embed] [--open]
  status       <run-dir>
  next         <run-dir>
  locate       <run-dir> <label>

Exit code 3 means "decision still pending": a reply was missing or refused.
"""
import argparse
import base64
import hashlib
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PENDING = 3
CLI = os.environ.get("HILLCLIMB_BIN", "hillclimb")
NOISE = 1

# Readiness is a deadline, not a sleep: a capture waits for network idle and a DOM that has stopped
# changing, and ends the moment both hold. The timeout is only the ceiling.
DEFAULT_LOAD_TIMEOUT_MS = 20000
DEFAULT_DOM_QUIET_MS = 500
DEFAULT_PIXEL_POLL_MS = 200
DEFAULT_SETTLE_CEILING_MS = 3000
# The dev-server probe before a capture: short, because the page-level wait is the real gate.
SERVER_READY_TIMEOUT_S = 5


def _use_color():
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _bold(text):
    return f"\033[1m{text}\033[0m" if _use_color() else str(text)


def _esc(val):
    return html.escape(str(val if val is not None else ""), quote=True)


def nxt(sub, root, rest=""):
    """A copy-pasteable next command. The `hc` wrapper already knows the run dir."""
    tail = "" if CLI == "hc" else f" {root}"
    return f"{CLI} {sub}{tail}" + (f" {rest}" if rest else "")


PROFILES = {
    "desktop": (1440, 900),
    "tablet": (768, 1024),
    "mobile": (390, 844),
}
DEFAULT_THEMES = ("light", "dark")
DEFAULT_VIEWPORTS = ("desktop", "mobile")


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


UNSET = "UNSET"


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dump(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(value, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def config_for(root):
    cfg = load(os.path.join(root, "config.json"))
    if cfg is None:
        print(f"WARNING: {root}/config.json is missing - run `hillclimb plan {root} --url ... --screen ... "
              f"--criteria ...` first. Falling back to unset values; the prompt will say \"{UNSET}\" "
              f"where your answers belong.", file=sys.stderr)
        return {
            "screen": UNSET, "criteria": [], "rounds": 4,
            "themes": list(DEFAULT_THEMES), "viewports": list(DEFAULT_VIEWPORTS),
            "states": [], "settled": [], "missing": True,
        }
    return cfg


def rd(root, label):
    return os.path.join(root, "rounds", label)


def parse_themes(raw, cfg=None):
    if raw:
        items = [t.strip().lower() for t in raw.split(",") if t.strip()]
        valid = [t for t in items if t in ("light", "dark")]
        if not valid:
            die(f"invalid --themes '{raw}'; use light, dark, or light,dark")
        return valid
    if cfg and cfg.get("themes"):
        return list(cfg["themes"])
    return list(DEFAULT_THEMES)


def parse_viewports(raw=None, cfg=None):
    if raw:
        items = [x.strip().lower() for x in raw.split(",") if x.strip()]
        bad = [x for x in items if x not in PROFILES]
        if bad:
            die(f"invalid viewport(s): {', '.join(bad)}; choose desktop, tablet, mobile")
        return list(dict.fromkeys(items))
    if cfg and cfg.get("viewports"):
        return list(cfg["viewports"])
    return list(DEFAULT_VIEWPORTS)


def format_settled(cfg):
    raw = cfg.get("settled")
    if not raw:
        return "(none yet)"
    if isinstance(raw, list):
        return "\n".join(f"- {item}" for item in raw) if raw else "(none yet)"
    return str(raw)


def _slugify(name):
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(name or "").strip().lower()).strip("-_")
    return slug or "state"


# ---------- cross-platform clipboard helpers ----------

def _clip_copy(text):
    try:
        if sys.platform.startswith("win"):
            p = subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
                               input=text, text=True, capture_output=True)
            if p.returncode == 0:
                return True
            p = subprocess.run(["clip"], input=text.encode("utf-16le"), capture_output=True)
            return p.returncode == 0
        if sys.platform == "darwin":
            return subprocess.run(["pbcopy"], input=text, text=True, capture_output=True).returncode == 0
        for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
            if shutil.which(cmd[0]):
                return subprocess.run(cmd, input=text, text=True, capture_output=True).returncode == 0
    except Exception:
        return False
    return False


def _clip_paste():
    try:
        if sys.platform.startswith("win"):
            p = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                               capture_output=True, text=True)
            if p.returncode == 0:
                return p.stdout
        elif sys.platform == "darwin":
            p = subprocess.run(["pbpaste"], capture_output=True, text=True)
            if p.returncode == 0:
                return p.stdout
        else:
            for cmd in (["wl-paste", "--no-newline"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "--clipboard", "--output"]):
                if shutil.which(cmd[0]):
                    p = subprocess.run(cmd, capture_output=True, text=True)
                    if p.returncode == 0:
                        return p.stdout
    except Exception:
        pass
    die("could not read clipboard. Save the reply to a file and pass its path instead.")


# ---------- Pillow / image helpers ----------

def _has_pillow():
    try:
        from PIL import Image, ImageChops  # noqa: F401
        return True
    except ImportError:
        return False


def _collect_images(base_dir):
    found = []
    if os.path.isdir(base_dir):
        for dirpath, _, files in os.walk(base_dir):
            for name in sorted(files):
                if name.lower().endswith((".png", ".jpg", ".jpeg")):
                    full = os.path.join(dirpath, name)
                    rel = os.path.relpath(full, base_dir)
                    found.append((rel, full))
    found.sort(key=lambda x: x[0])
    return found


def _prepare_upload_dir(src_dir, dst_dir, max_side=1100, only_rels=None):
    """Create a flat upload folder with downscaled copies (<= max_side px) so originals stay untouched."""
    if os.path.isdir(dst_dir):
        shutil.rmtree(dst_dir)
    os.makedirs(dst_dir, exist_ok=True)
    imgs = _collect_images(src_dir)
    allow = {r.replace("\\", "/") for r in only_rels} if only_rels is not None else None
    out_paths = []
    use_pil = _has_pillow()
    for rel, full in imgs:
        norm_rel = rel.replace("\\", "/")
        if allow is not None and norm_rel not in allow:
            continue
        flat_name = rel.replace(os.sep, "_").replace("/", "_")
        out_path = os.path.join(dst_dir, flat_name)
        if use_pil:
            from PIL import Image
            im = Image.open(full)
            w, h = im.size
            scale = max_side / max(w, h)
            if scale < 1.0:
                im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
            im.save(out_path, optimize=True)
        else:
            shutil.copy2(full, out_path)
        out_paths.append(out_path)
    return out_paths


def _make_diff_heatmap(old_path, new_path, out_path):
    """Generate a 2-color directional pixel-diff heatmap (Red = old/moved from, Cyan = new/moved to).

    Returns (ok: bool, changed_pct: float). Full browser viewport is evaluated (no mobile status-bar crop).
    """
    if not _has_pillow():
        return False, 0.0
    try:
        from PIL import Image, ImageChops
        a = Image.open(old_path).convert("RGB")
        b = Image.open(new_path).convert("RGB")
        if a.size != b.size:
            b = b.resize(a.size, Image.BILINEAR)
        w, h = a.size

        ga = a.convert("L")
        gb = b.convert("L")
        gray_diff = ImageChops.difference(a, b).convert("L")
        changed_mask = gray_diff.point(lambda p: 255 if p > 14 else 0)

        active_pixels = max(1, w * h)
        changed_pixels = changed_mask.histogram()[255]
        changed_pct = round((changed_pixels / active_pixels) * 100.0, 1)

        sample = ga.resize((32, 32), Image.BILINEAR).tobytes()
        is_light = (sum(sample) / len(sample)) >= 128

        brighter_in_new = ImageChops.subtract(gb, ga)
        brighter_in_old = ImageChops.subtract(ga, gb)
        old_raw, new_raw = (brighter_in_new, brighter_in_old) if is_light else (brighter_in_old, brighter_in_new)

        old_alpha = ImageChops.multiply(changed_mask, old_raw.point(lambda p: 115 if p > 10 else 0))
        new_alpha = ImageChops.multiply(changed_mask, new_raw.point(lambda p: 120 if p > 10 else 0))

        either = ImageChops.lighter(old_alpha, new_alpha).point(lambda p: 255 if p > 0 else 0)
        hue_only = ImageChops.subtract(changed_mask, either).point(lambda p: 110 if p > 0 else 0)
        new_alpha = ImageChops.lighter(new_alpha, hue_only)

        dimmed = gb.point(lambda p: int(p * 0.68)).convert("RGB")
        red_layer = Image.new("RGB", (w, h), (255, 75, 75))
        cyan_layer = Image.new("RGB", (w, h), (0, 215, 190))

        out = Image.composite(red_layer, dimmed, old_alpha)
        out = Image.composite(cyan_layer, out, new_alpha)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        out.save(out_path, optimize=True)
        return True, changed_pct
    except Exception:
        return False, 0.0


# ---------- plan & settle ----------

def cmd_plan(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    themes = parse_themes(getattr(args, "themes", None))
    viewports = parse_viewports(getattr(args, "viewports", None))
    reviewer_mode = getattr(args, "reviewer_mode", None)
    subagent_model = getattr(args, "subagent_model", None)
    motion = getattr(args, "motion", None)
    if os.path.exists(cfg_path):
        cfg = load(cfg_path)
        if reviewer_mode:
            cfg["reviewer_mode"] = reviewer_mode
        if motion:
            cfg["motion"] = motion
        if "motion" not in cfg:
            cfg["motion"] = "off"
        if subagent_model is not None:
            cfg["subagent_model"] = subagent_model
        if "reviewer_mode" not in cfg:
            cfg["reviewer_mode"] = "manual"
        if getattr(args, "themes", None):
            cfg["themes"] = themes
        if getattr(args, "viewports", None):
            cfg["viewports"] = viewports
        if getattr(args, "url", None):
            cfg["url"] = args.url
        if getattr(args, "wait_selector", None):
            cfg["wait_selector"] = args.wait_selector
        if getattr(args, "locale", None):
            cfg["locale"] = args.locale
        for key in ("src", "settle_ms", "scroll", "storage_state"):
            if getattr(args, key, None) not in (None, ""):
                cfg[key] = getattr(args, key)
        dump(cfg_path, cfg)
        print(f"run already planned: {root}")
    else:
        criteria = [c.strip() for c in (args.criteria or "").split(",") if c.strip()]
        cfg = {
            "screen": args.screen or "main page",
            "criteria": criteria,
            "rounds": args.rounds,
            "themes": themes,
            "viewports": viewports,
            "url": getattr(args, "url", None),
            "wait_selector": getattr(args, "wait_selector", None),
            "locale": getattr(args, "locale", None),
            "full_page": bool(getattr(args, "full_page", False)),
            "states": [],
            "settled": [],
            "created": now(),
            "reviewer_mode": reviewer_mode or "manual",
            "subagent_model": subagent_model or ("pro" if (reviewer_mode or "manual") == "subagent" else ""),
            "reviewer": (
                f"isolated subagent ({subagent_model or 'pro'}), fresh session, images + prompt only"
                if (reviewer_mode or "manual") == "subagent"
                else "vision API judge, one automated call per round"
                if (reviewer_mode or "manual") == "api"
                else "external vision pass, fresh chat, one per round"
            ),
            "src": getattr(args, "src", None),
            "settle_ms": getattr(args, "settle_ms", None) or 900,
            "scroll": getattr(args, "scroll", None) or 0,
            "storage_state": getattr(args, "storage_state", None) or "",
            "motion": motion or "off",
        }
        dump(cfg_path, cfg)
    os.makedirs(os.path.join(root, "shots"), exist_ok=True)
    print(f"page     : {cfg['screen']}")
    print(f"url      : {cfg.get('url') or '(not set; supply --url)'}")
    print(f"criteria : {', '.join(cfg['criteria']) or '(not set yet)'}")
    print(f"themes   : {', '.join(cfg.get('themes', DEFAULT_THEMES))}")
    print(f"viewports: {', '.join(cfg.get('viewports', DEFAULT_VIEWPORTS))}")
    rm = cfg.get("reviewer_mode") or "manual"
    sm = cfg.get("subagent_model") or ""
    if rm == "subagent":
        print("reviewer : subagent" + (f" (model: {sm})" if sm else ""))
    elif rm == "api":
        detected = _detect_api_providers()
        print("reviewer : api" + (
            f" (provider: {detected[0][0]} via {detected[0][1]})" if detected
            else " (no key set yet: GEMINI_API_KEY, OPENAI_API_KEY or OPENROUTER_API_KEY)"
        ))
    else:
        print(f"reviewer : {rm}")
    print(f"motion   : {cfg.get('motion') or 'off'}")
    print(f"states   : {len(cfg.get('states') or [])} interactive state(s)")
    print(f"budget   : {cfg['rounds']} rounds")
    print(f"shots go : {os.path.join(root, 'shots')}/<label>/<theme>/<viewport>.png")


def cmd_settle(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    cfg = load(cfg_path)
    if not cfg:
        die(f"no config.json in {root}; run start or plan first")
    existing = cfg.get("settled") or []
    if isinstance(existing, str):
        existing = [ln.lstrip("- ").strip() for ln in existing.splitlines() if ln.strip()]

    if args.clear:
        cfg["settled"] = []
        dump(cfg_path, cfg)
        print("cleared all settled decisions")
        return
    if args.decision:
        existing.append(args.decision.strip())
        cfg["settled"] = existing
        dump(cfg_path, cfg)
        print(f"settled #{len(existing)}: {args.decision.strip()}")
        return
    if not existing:
        print("(no settled decisions yet)")
    else:
        for idx, item in enumerate(existing, 1):
            print(f"  {idx}. {item}")


# ---------- Playwright DOM Discovery & Interactive States (0 tokens) ----------

_PLAYWRIGHT_DISCOVER = r"""const { chromium } = await import('playwright');
const cfg = JSON.parse(process.argv[1]);
const launchOptions = { headless: true };
if (process.env.CHROME_PATH) launchOptions.executablePath = process.env.CHROME_PATH;
const browser = await chromium.launch(launchOptions).catch((error) => {
  // A Chrome already on the machine is a browser: the downloaded Chromium is not the
  // only way to capture a page, and asking for it again fails on a box that has one.
  if (!launchOptions.executablePath) return chromium.launch({ headless: true, channel: 'chrome' });
  throw error;
});
try {
  const context = await browser.newContext({
    viewport: { width: cfg.width, height: cfg.height },
    deviceScaleFactor: 1,
    reducedMotion: 'reduce',
  });
  const page = await context.newPage();
  page.setDefaultTimeout(30000);
  await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  if (cfg.waitSelector) await page.locator(cfg.waitSelector).first().waitFor({ state: 'visible', timeout: 30000 });
  await page.waitForTimeout(cfg.settleMs || 700);
  const items = await page.evaluate(() => {
    const sel = 'button, a[href], [role="button"], [role="tab"], [role="menuitem"], [role="combobox"], summary, input[type="checkbox"], input[type="radio"], [aria-haspopup], [aria-expanded]';
    const nodes = Array.from(document.querySelectorAll(sel));
    const vw = Math.max(1, window.innerWidth);
    const vh = Math.max(1, window.innerHeight);
    const out = [];
    for (const el of nodes) {
      const style = window.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity || '1') === 0) continue;
      if (el.disabled || el.getAttribute('aria-disabled') === 'true') continue;
      const rect = el.getBoundingClientRect();
      if (rect.width < 4 || rect.height < 4) continue;
      const cx = Math.round(rect.left + rect.width / 2);
      const cy = Math.round(rect.top + rect.height / 2);
      const testid = (el.getAttribute('data-testid') || el.getAttribute('data-test') || el.getAttribute('data-cy') || '').trim();
      const id = (el.id || '').trim();
      const aria = (el.getAttribute('aria-label') || el.getAttribute('title') || '').trim();
      const text = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80);
      out.push({
        tag: el.tagName.toLowerCase(),
        role: (el.getAttribute('role') || '').trim(),
        testid,
        id,
        aria_label: aria,
        text,
        bounds: [Math.round(rect.left), Math.round(rect.top), Math.round(rect.right), Math.round(rect.bottom)],
        center: [cx, cy],
        rel: [Number((cx / vw).toFixed(4)), Number((cy / vh).toFixed(4))],
      });
    }
    return out;
  });
  console.log(JSON.stringify({ viewport: [cfg.width, cfg.height], elements: items }));
  await context.close();
} finally { await browser.close(); }
"""


def _normalize_discovered_dom(raw_items):
    """Assign deterministic priority selectors: testid > id > aria/text > rel."""
    items = []
    seen = set()
    for e in raw_items or []:
        testid = (e.get("testid") or "").strip()
        eid = (e.get("id") or "").strip()
        aria = (e.get("aria_label") or "").strip()
        text = (e.get("text") or "").strip()
        label = aria or text
        rel = e.get("rel") or [0.5, 0.5]

        if testid:
            sel_type = "testid"
            target = testid
            selector = f'[data-testid="{testid}"]'
        elif eid:
            sel_type = "id"
            target = eid
            selector = f"#{eid}"
        elif label:
            sel_type = "text"
            target = label
            selector = f'[aria-label="{aria}"]' if aria else ""
        else:
            sel_type = "rel"
            target = f"{rel[0]},{rel[1]}"
            selector = ""

        dedup_key = (sel_type, target, round(float(rel[0]), 2), round(float(rel[1]), 2))
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        items.append({
            "index": len(items) + 1,
            "sel_type": sel_type,
            "target": target,
            "selector": selector,
            "tag": e.get("tag", ""),
            "role": e.get("role", ""),
            "testid": testid,
            "id": eid,
            "aria_label": aria,
            "text": text,
            "bounds": e.get("bounds") or [0, 0, 0, 0],
            "center": e.get("center") or [0, 0],
            "rel": [round(float(rel[0]), 4), round(float(rel[1]), 4)],
        })
    return items


def cmd_discover(args):
    root = args.run_dir
    os.makedirs(root, exist_ok=True)
    dom_file = getattr(args, "dom_file", None)
    if dom_file:
        if not os.path.exists(dom_file):
            die(f"DOM JSON file not found: {dom_file}")
        raw = load(dom_file) or {}
        vp = raw.get("viewport") or [1440, 900]
        raw_elements = raw.get("elements") if isinstance(raw, dict) else raw
    else:
        cfg = config_for(root) if os.path.exists(os.path.join(root, "config.json")) else {}
        url = getattr(args, "url", None) or cfg.get("url")
        if not url:
            die('no URL configured. Pass --url "http://localhost:3000" or run `start --url ...` first.')
        if not shutil.which("node"):
            die("Node.js is required for Playwright discovery. Install Node.js 18+ and retry.")
        vp_name = (getattr(args, "viewport", None) or "desktop").lower()
        if vp_name not in PROFILES:
            die(f"invalid --viewport '{vp_name}'; choose desktop, tablet, or mobile")
        vw, vh = PROFILES[vp_name]
        options = {
            "url": url, "width": vw, "height": vh,
            "waitSelector": getattr(args, "wait_selector", None) or cfg.get("wait_selector"),
            "settleMs": 700,
        }
        try:
            proc = subprocess.run(["node", "--input-type=module", "-e", _PLAYWRIGHT_DISCOVER, json.dumps(options)],
                                  text=True, capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            die("Playwright discovery timed out after 120s; check the dev server and URL.")
        if proc.returncode:
            details = (proc.stderr or proc.stdout).strip()
            if "Cannot find package 'playwright'" in details or "ERR_MODULE_NOT_FOUND" in details:
                die("Playwright not found in this project. Run `npm install -D playwright && npx playwright install chromium`.")
            if NO_BROWSER.search(details):
                die(NO_BROWSER_MESSAGE)
            die("Playwright discovery failed:\n" + details)
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        vp = payload.get("viewport") or [vw, vh]
        raw_elements = payload.get("elements") or []

    items = _normalize_discovered_dom(raw_elements)
    out_path = os.path.join(root, "discovered.json")
    dump(out_path, {"viewport": vp, "count": len(items), "elements": items, "saved": now()})

    if not items:
        print("discover: 0 interactive elements found on page.")
        return

    limit = getattr(args, "limit", 25)
    limit = 25 if limit is None else int(limit)
    shown = items if (limit <= 0 or len(items) <= limit) else items[:limit]

    print(f"discovered {len(items)} interactive element(s) ({vp[0]}x{vp[1]}) -> {out_path}:\n")
    for item in shown:
        idx = item["index"]
        stype = item["sel_type"]
        tgt = item["target"]
        rx, ry = item["rel"]
        tag = f"[{stype:<6}]"
        if stype == "rel":
            display = f"<{item['tag']}> (unlabeled) rel=({rx}, {ry})"
        else:
            display = f'"{tgt}"  <{item["tag"]}> rel=({rx}, {ry})'
        print(f"  #{idx:<2} {tag} {display}")
    if len(shown) < len(items):
        print(f"\n  ... showing first {len(shown)} of {len(items)} elements (full list in {out_path}; pass --limit 0 to print all)")
    print("\nTo register a state (e.g. a Modal, Drawer, Dropdown, or Tab):")
    add_hint = nxt('state', root, 'add "<state-name>" --pick 1 --reset escape')
    print(f"  {add_hint}")


_DESTRUCTIVE_LABEL_RE = re.compile(
    r"\b(delete|remove|logout|log\s*out|sign\s*out|erase|destroy|deactivate|wipe)\b|حذف|تسجيل\s*الخروج|خروج",
    re.I,
)


def cmd_state(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    cfg = load(cfg_path)
    if not cfg:
        die(f"no config.json in {root}; run `start` or `plan` first")

    action = args.action
    states = list(cfg.get("states") or [])

    if action == "list":
        if not states:
            print("(no interactive states configured yet; run `discover` first)")
            return
        for idx, st in enumerate(states, 1):
            vp_txt = f" viewports={','.join(st['viewports'])}" if st.get("viewports") else ""
            print(f"  {idx}. {st['name']}  [{st.get('sel_type', 'css')}: {st.get('target')}]{vp_txt}  reset={st.get('reset', 'escape')}")
        return

    if action == "clear":
        cfg["states"] = []
        dump(cfg_path, cfg)
        print("cleared all interactive states")
        return

    if action == "remove":
        if not args.name:
            die("state remove requires <name>")
        slug = _slugify(args.name)
        kept_states = [s for s in states if _slugify(s.get("name")) != slug]
        if len(kept_states) == len(states):
            die(f"no state named '{args.name}'")
        cfg["states"] = kept_states
        dump(cfg_path, cfg)
        print(f"removed state: {slug}")
        return

    if action == "add":
        if not args.name:
            die("state add requires <name> (e.g. `state add filter-modal --pick 2`)")
        slug = _slugify(args.name)
        reset = (args.reset or "escape").strip()
        if reset not in ("escape", "click_again", "reload", "none") and not reset.startswith("click:"):
            die(f"invalid --reset '{reset}'; use escape, click_again, click:<selector>, reload, or none")
        wait_ms = int(args.wait_ms or 500)
        st_vps = parse_viewports(args.viewports) if getattr(args, "viewports", None) else None

        sel_type = None
        target = None
        selector = ""
        rel = None

        if getattr(args, "pick", None) is not None:
            disc = load(os.path.join(root, "discovered.json"))
            if not disc or not disc.get("elements"):
                die(f"no discovered.json in {root}; run `discover` first or pass --selector / --text / --testid")
            idx = int(args.pick)
            match = next((e for e in disc["elements"] if int(e.get("index", 0)) == idx), None)
            if not match:
                die(f"element #{idx} not found in discovered.json (valid: 1..{len(disc['elements'])})")
            sel_type = match["sel_type"]
            target = match["target"]
            selector = match.get("selector") or ""
            rel = match.get("rel")
        elif getattr(args, "testid", None):
            sel_type = "testid"
            target = args.testid.strip()
            selector = f'[data-testid="{target}"]'
        elif getattr(args, "selector", None):
            sel_type = "css"
            target = args.selector.strip()
            selector = target
        elif getattr(args, "text", None):
            sel_type = "text"
            target = args.text.strip()
        else:
            die("state add needs one of: --pick N, --testid \"id\", --selector \"css\", or --text \"Label\"")

        # 0-token safety guard for destructive-looking labels (Delete, Logout, Sign Out, ...)
        if _DESTRUCTIVE_LABEL_RE.search(str(target or "")):
            if reset in ("none", "click_again"):
                die(
                    f"safety block: '{target}' looks destructive; --reset '{reset}' is forbidden. "
                    "Only automate it when it opens a safe confirmation dialog, and pass --reset escape "
                    "or --reset \"click:<cancel selector>\" so the confirm button is never clicked."
                )
            print(
                f"SAFETY NOTE: '{target}' matched a destructive keyword - make sure it opens a "
                f"confirmation dialog first (the state is closed with reset={reset}; the confirm "
                "button is never clicked).",
                file=sys.stderr,
            )

        pre_taps = [str(t).strip() for t in (getattr(args, "pre_tap", None) or []) if str(t).strip()]
        fills = []
        for raw in (getattr(args, "fill", None) or []):
            spec = str(raw)
            if "=" not in spec:
                die("--fill needs TARGET=TEXT (e.g. --fill 'css=#search=hello'); got '" + spec + "'")
            # Split on the LAST '=' so a prefixed target keeps its own '=' (css=#search=hello).
            fill_target, fill_text = spec.rsplit("=", 1)
            fill_target = fill_target.strip()
            if not fill_target:
                die("--fill needs TARGET=TEXT (e.g. --fill 'css=#search=hello'); got '" + spec + "'")
            fills.append({"target": fill_target, "text": fill_text})

        entry = {
            "name": slug,
            "sel_type": sel_type,
            "target": target,
            "selector": selector,
            "reset": reset,
            "wait_ms": wait_ms,
        }
        if rel:
            entry["rel"] = rel
        if st_vps:
            entry["viewports"] = st_vps
        if pre_taps:
            entry["pre_taps"] = pre_taps
        if fills:
            entry["fills"] = fills

        replaced = False
        for i, existing in enumerate(states):
            if _slugify(existing.get("name")) == slug:
                states[i] = entry
                replaced = True
                break
        if not replaced:
            states.append(entry)

        cfg["states"] = states
        dump(cfg_path, cfg)
        verb = "updated" if replaced else "added"
        vp_note = f" viewports={','.join(st_vps)}" if st_vps else ""
        extra = ""
        if pre_taps:
            extra += f" pre_taps={len(pre_taps)}"
        if fills:
            extra += f" fills={len(fills)}"
        print(f"{verb} state '{slug}': {sel_type}={target} reset={reset} wait={wait_ms}ms{vp_note}{extra}")
        return

    die(f"unknown state action '{action}'; use list, add, remove, or clear")


# ---------- Playwright web capture (base viewports + interactive states) ----------

_PLAYWRIGHT_CAPTURE = r"""const { chromium } = await import('playwright');
const fs = await import('node:fs/promises');
const cfg = JSON.parse(process.argv[1]);
const errors = [];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function locateTrigger(page, st) {
  if (st.sel_type === 'testid') {
    const loc = page.getByTestId(st.target).first();
    if (await loc.count()) return loc;
  }
  if (st.selector) {
    const loc = page.locator(st.selector).first();
    if (await loc.count()) return loc;
  }
  if (st.sel_type === 'text') {
    for (const role of ['button', 'tab', 'link', 'menuitem']) {
      const byRole = page.getByRole(role, { name: st.target }).first();
      if (await byRole.count()) return byRole;
    }
    const byText = page.getByText(st.target, { exact: false }).first();
    if (await byText.count()) return byText;
  }
  return null;
}

// A pre-tap or fill target: 'text=Foo', 'testid=foo', 'css=#id', or a bare CSS selector.
async function locateSpec(page, spec) {
  const raw = String(spec || '').trim();
  if (!raw) return null;
  if (raw.startsWith('text=')) {
    const value = raw.slice(5).trim();
    for (const role of ['button', 'menuitem', 'tab', 'link', 'option']) {
      const byRole = page.getByRole(role, { name: value }).first();
      if (await byRole.count()) return byRole;
    }
    const byText = page.getByText(value, { exact: false }).first();
    return (await byText.count()) ? byText : null;
  }
  if (raw.startsWith('testid=')) {
    const loc = page.getByTestId(raw.slice(7).trim()).first();
    return (await loc.count()) ? loc : null;
  }
  const sel = raw.startsWith('css=') ? raw.slice(4).trim() : raw;
  const loc = page.locator(sel).first();
  return (await loc.count()) ? loc : null;
}

// What the page shows and how it is built, for the second-frame comparison. No model calls: DOM only.
async function domState(page) {
  return await page.evaluate(() => {
    const shown = (el) => {
      const r = el.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) return false;
      const st = getComputedStyle(el);
      return st.visibility !== 'hidden' && st.display !== 'none' && Number(st.opacity || 1) > 0.05;
    };
    const all = document.body ? Array.from(document.body.querySelectorAll('*')) : [];
    const els = all.filter(shown);
    const sig = els.slice(0, 400).map((el) => {
      const r = el.getBoundingClientRect();
      const role = el.getAttribute('role') || el.tagName.toLowerCase();
      return role + '|' + Math.round(r.x) + ',' + Math.round(r.y) + ',' + Math.round(r.width) + 'x' + Math.round(r.height);
    });
    const labels = [];
    const push = (t) => {
      const v = (t || '').replace(/\s+/g, ' ').trim();
      if (v && v.length <= 80 && labels.indexOf(v) < 0) labels.push(v);
    };
    for (const el of els) {
      push(el.getAttribute('aria-label'));
      if (el.tagName === 'IMG') push(el.getAttribute('alt'));
      if (['INPUT', 'TEXTAREA', 'SELECT'].indexOf(el.tagName) >= 0) push(el.getAttribute('placeholder'));
      for (const node of el.childNodes) {
        if (node.nodeType === 3) push(node.textContent);
      }
    }
    return { sig: sig, labels: labels.slice(0, 400) };
  });
}

// Resolve as soon as the DOM stops changing: no mutation for `quietMs`, or false at the deadline.
async function waitForDomStable(page, timeoutMs, quietMs) {
  return await page.evaluate(([timeout, quiet]) => new Promise((resolve) => {
    let timer = null;
    let deadline = null;
    let observer = null;
    const finish = (ok) => {
      if (observer) observer.disconnect();
      if (timer) clearTimeout(timer);
      if (deadline) clearTimeout(deadline);
      resolve(ok);
    };
    const kick = () => {
      if (timer) clearTimeout(timer);
      timer = setTimeout(() => finish(true), quiet);
    };
    observer = new MutationObserver(kick);
    observer.observe(document.documentElement, { childList: true, subtree: true, attributes: true, characterData: true });
    deadline = setTimeout(() => finish(false), Math.max(1, timeout));
    kick();
  }), [timeoutMs, quietMs]);
}

// Readiness: network idle first, then a DOM that has stopped changing. The ceiling is a deadline the wait
// may finish well before, not a fixed sleep.
// A cheap hash of what the viewport looks like, so two moments can be compared without keeping both.
function pixelHash(buf) {
  let hash = 0x811c9dc5;
  // Sample every seventh byte on a real screenshot (hundreds of KB) so the check stays cheap; a short
  // buffer is read whole, so two tiny buffers can never collide by stepping over the one byte that changed.
  const stride = buf.length > 4096 ? 7 : 1;
  for (let i = 0; i < buf.length; i += stride) {
    hash ^= buf[i];
    hash = Math.imul(hash, 0x01000193) >>> 0;
  }
  return hash.toString(16) + ':' + buf.length;
}

// Ready means the pixels stopped moving, not that the DOM went quiet: a clock, a ticker or a live
// region keeps mutating the DOM while the page looks the same, and that used to burn the whole ceiling.
// Nothing here compares one round with another; it only asks whether this page has settled now.
async function waitForReady(page, cfg, tag) {
  const started = Date.now();
  const deadline = started + (cfg.loadTimeoutMs || 20000);
  const quietMs = cfg.domQuietMs || 500;
  const pollMs = cfg.pixelPollMs || 200;
  const ceilingMs = cfg.settleCeilingMs || 3000;
  let networkOk = true;
  try {
    await page.waitForLoadState('networkidle', { timeout: Math.max(1, deadline - Date.now()) });
  } catch (e) {
    networkOk = false;
  }
  // The DOM observer is the cheap first signal: a quiet DOM needs one matching frame, a busy one
  // needs the quiet window itself, sampled.
  const domQuiet = await waitForDomStable(page, Math.max(quietMs + pollMs, 1000), quietMs);
  const needed = domQuiet ? 2 : Math.max(2, Math.ceil(quietMs / pollMs) + 1);
  // The ceiling counts from the start of the wait, so the DOM probe is part of the budget, not on top of it.
  const ceiling = Math.min(started + ceilingMs, deadline);
  let last = '';
  let matches = 0;
  while (Date.now() < ceiling) {
    // 'disabled' fast-forwards finite animations and rewinds infinite ones to their start, so a spinner
    // does not make a settled page look unsettled; real content still arriving changes the pixels.
    const buf = await page.screenshot({ animations: 'disabled', caret: 'hide' });
    const hash = pixelHash(buf);
    matches = hash === last ? matches + 1 : 0;
    last = hash;
    if (matches >= needed - 1) {
      const waited = (Date.now() - started) / 1000;
      const how = domQuiet ? 'network idle + DOM quiet' : 'network idle + pixels stable';
      console.log('page ready : ' + tag + (networkOk ? ' ' + how : ' network still busy, pixels stable')
        + ' in ' + waited.toFixed(1) + 's');
      return true;
    }
    await new Promise((r) => setTimeout(r, pollMs));
  }
  const waited = (Date.now() - started) / 1000;
  console.log('page ready : ' + tag + ' still animating after ' + waited.toFixed(1)
    + 's - captured anyway');
  return false;
}

// Pause the page, take the frame, let it run again. The page is frozen only around the shot: every click,
// scroll and state change before it happens while the app is running normally.
async function shot(page, cdp, opts) {
  if (!cdp) return await page.screenshot(opts);
  try {
    await cdp.send('Page.setWebLifecycleState', { state: 'frozen' });
    const buf = await Promise.race([page.screenshot(opts), sleep(cfg.pauseTimeoutMs || 4000).then(() => null)]);
    await cdp.send('Page.setWebLifecycleState', { state: 'active' });
    if (buf) return buf;
  } catch (e) {
    try { await cdp.send('Page.setWebLifecycleState', { state: 'active' }); } catch (e2) {}
  }
  try {
    await cdp.send('Debugger.enable');
    await cdp.send('Debugger.pause');
    const buf = await Promise.race([page.screenshot(opts), sleep(2500).then(() => null)]);
    await cdp.send('Debugger.resume');
    if (buf) return buf;
  } catch (e) {
    try { await cdp.send('Debugger.resume'); } catch (e2) {}
  }
  return await page.screenshot(opts);
}

const samePath = (page) => {
  try { return new URL(page.url()).pathname === new URL(cfg.url).pathname; } catch (e) { return true; }
};

// In pause mode the page keeps running between shots, so a timer can still walk it away mid-run.
// A shot of the destination page is worse than no shot: skip it and say so.
async function guardedShot(page, cdp, opts, label) {
  if (cdp && !samePath(page)) {
    console.error('WARNING: the page navigated away before ' + label + ' (' + page.url() + '); that shot is skipped');
    return false;
  }
  await shot(page, cdp, opts);
  return true;
}

const launchOptions = { headless: true };
if (process.env.CHROME_PATH) launchOptions.executablePath = process.env.CHROME_PATH;
const browser = await chromium.launch(launchOptions).catch((error) => {
  // A Chrome already on the machine is a browser: the downloaded Chromium is not the
  // only way to capture a page, and asking for it again fails on a box that has one.
  if (!launchOptions.executablePath) return chromium.launch({ headless: true, channel: 'chrome' });
  throw error;
});
const captured = [];
const probes = [];
const motion = { mode: cfg.motionMode || 'off', frames: [], video: '' };
let motionTaken = false;
try {
  for (const theme of cfg.themes) {
    for (const vp of cfg.viewports) {
      const contextOptions = {
        viewport: { width: vp.width, height: vp.height },
        deviceScaleFactor: 1,
        colorScheme: theme,
        reducedMotion: 'reduce',
        locale: cfg.locale || undefined,
      };
      // An optional saved session (cookies + localStorage), so a page behind a login can be captured.
      if (cfg.storageState) contextOptions.storageState = cfg.storageState;
      // Motion records the first base capture only: one video, or one set of frames.
      const motionHere = motion.mode !== 'off' && !motionTaken;
      if (motionHere && motion.mode === 'video') {
        contextOptions.recordVideo = { dir: cfg.motionDir, size: { width: vp.width, height: vp.height } };
      }
      const context = await browser.newContext(contextOptions);
      // The hold flag the generated guard reads. Set before any page script runs, so a splash cannot win.
      await context.addInitScript(() => { window.__hillclimbHold = true; });
      const page = await context.newPage();
      page.setDefaultTimeout(30000);
      page.on('pageerror', (e) => errors.push(theme + '/' + vp.name + ': ' + String(e && e.message ? e.message : e)));
      const cdp = cfg.pauseMode ? await context.newCDPSession(page) : null;
      const fullPage = Boolean(cfg.fullPage) && !cdp;
      await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 60000 });
      if (cfg.waitSelector) await page.locator(cfg.waitSelector).first().waitFor({ state: 'visible', timeout: 30000 });
      await page.emulateMedia({ colorScheme: theme, reducedMotion: 'reduce' });
      await waitForReady(page, cfg, theme + '/' + vp.name);
      if (cfg.settleMs) await page.waitForTimeout(cfg.settleMs);

      const dir = cfg.outDir + '/' + theme;
      await fs.mkdir(dir, { recursive: true });
      const basePath = dir + '/' + vp.name + '.png';
      if (cdp && !samePath(page)) {
        console.error('WARNING: ' + theme + '/' + vp.name + ': the page left ' + cfg.url + ' before the baseline');
      }
      await shot(page, cdp, { path: basePath, fullPage: fullPage, animations: 'disabled' });
      captured.push({ file: theme + '/' + vp.name + '.png', theme: theme, viewport: vp.name, state: 'default', width: vp.width, height: vp.height, paused: Boolean(cdp) });
      console.log('captured ' + basePath + ' (' + vp.width + 'x' + vp.height + ', ' + theme + ')');

      if (motionHere && motion.mode !== 'video') {
        await fs.mkdir(cfg.motionDir, { recursive: true });
        for (let f = 1; f <= cfg.motionFrames; f += 1) {
          if (f > 1) await page.waitForTimeout(cfg.motionIntervalMs);
          const framePath = cfg.motionDir + '/frame-' + String(f).padStart(2, '0') + '.png';
          // animations: 'allow' - 'disabled' finishes and rewinds CSS animations, so every frame would be identical.
          await shot(page, cdp, { path: framePath, fullPage: false, animations: 'allow' });
          motion.frames.push(framePath);
        }
        console.log('motion ' + motion.frames.length + ' frame(s) -> ' + cfg.motionDir);
      }
      if (motionHere) motionTaken = true;

      const baseDom = await domState(page);
      if (cfg.probeMs) {
        await page.waitForTimeout(cfg.probeMs);
        await fs.mkdir(cfg.probeDir, { recursive: true });
        const probePath = cfg.probeDir + '/' + theme + '__' + vp.name + '.png';
        await shot(page, cdp, { path: probePath, fullPage: false, animations: 'disabled' });
        probes.push({ file: theme + '/' + vp.name + '.png', probe: probePath, baseDom: baseDom, laterDom: await domState(page) });
      }

      for (let step = 1; step <= (cfg.scrollSteps || 0); step += 1) {
        const before = await page.evaluate(() => window.scrollY);
        await page.evaluate(() => window.scrollBy(0, Math.round(window.innerHeight * 0.9)));
        await page.waitForTimeout(cfg.settleMs || 900);
        const after = await page.evaluate(() => window.scrollY);
        if (after === before) {
          console.log('scroll ' + step + ': reached the end of the page, stopping early');
          break;
        }
        const slicePath = dir + '/' + vp.name + '-scroll-' + step + '.png';
        if (!await guardedShot(page, cdp, { path: slicePath, fullPage: false, animations: 'disabled' },
                               'scroll ' + step)) break;
        captured.push({ file: theme + '/' + vp.name + '-scroll-' + step + '.png', theme: theme, viewport: vp.name, state: 'scroll-' + step, width: vp.width, height: vp.height, paused: Boolean(cdp) });
        console.log('captured ' + slicePath + ' (scroll ' + step + ')');
      }
      if (cfg.scrollSteps) await page.evaluate(() => window.scrollTo(0, 0));

      if (cdp && (cfg.states || []).length) {
        // a fresh load gives the interactive states their own timer window
        await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 60000 });
        if (cfg.waitSelector) await page.locator(cfg.waitSelector).first().waitFor({ state: 'visible', timeout: 30000 });
        await waitForReady(page, cfg, theme + '/' + vp.name + ' (states)');
        if (cfg.settleMs) await page.waitForTimeout(cfg.settleMs);
      }
      for (const st of (cfg.states || [])) {
        if (st.viewports && st.viewports.length && st.viewports.indexOf(vp.name) < 0) continue;
        // Prerequisites: open the parent menu/section, and type whatever the state needs, before the trigger.
        let prerequisitesOk = true;
        for (const pre of (st.pre_taps || [])) {
          const preEl = await locateSpec(page, pre);
          if (!preEl) {
            console.error('WARNING: ' + theme + '/' + vp.name + " state '" + st.name + "': pre-tap '" + pre + "' not found, skipping the state");
            prerequisitesOk = false;
            break;
          }
          await preEl.click({ timeout: 8000 });
          await page.waitForTimeout(st.wait_ms || 500);
        }
        if (!prerequisitesOk) continue;
        for (const entry of (st.fills || [])) {
          const field = await locateSpec(page, entry.target);
          if (!field) {
            console.error('WARNING: ' + theme + '/' + vp.name + " state '" + st.name + "': fill target '" + entry.target + "' not found, skipping the state");
            prerequisitesOk = false;
            break;
          }
          await field.fill(String(entry.text == null ? '' : entry.text), { timeout: 8000 });
        }
        if (!prerequisitesOk) continue;
        const loc = await locateTrigger(page, st);
        if (loc) {
          await loc.scrollIntoViewIfNeeded().catch(() => {});
          await loc.click({ timeout: 8000 });
        } else if (st.rel && st.rel.length === 2) {
          await page.mouse.click(Math.round(st.rel[0] * vp.width), Math.round(st.rel[1] * vp.height));
        } else {
          console.error('WARNING: ' + theme + '/' + vp.name + " state '" + st.name + "': trigger '" + st.target + "' not found, skipping");
          continue;
        }
        await page.waitForTimeout(st.wait_ms || 500);
        const stPath = dir + '/' + vp.name + '-state-' + st.name + '.png';
        if (!await guardedShot(page, cdp, { path: stPath, fullPage: false, animations: 'disabled' },
                               'state ' + st.name)) continue;
        captured.push({ file: theme + '/' + vp.name + '-state-' + st.name + '.png', theme: theme, viewport: vp.name, state: 'state-' + st.name, width: vp.width, height: vp.height, paused: Boolean(cdp) });
        console.log('captured ' + stPath + " (state '" + st.name + "')");

        const reset = st.reset || 'escape';
        if (reset === 'escape') {
          await page.keyboard.press('Escape');
          await page.waitForTimeout(350);
        } else if (reset === 'click_again') {
          if (loc) await loc.click({ timeout: 5000 }).catch(() => {});
          else if (st.rel && st.rel.length === 2) await page.mouse.click(Math.round(st.rel[0] * vp.width), Math.round(st.rel[1] * vp.height));
          await page.waitForTimeout(350);
        } else if (reset.startsWith('click:')) {
          const rSel = reset.slice(6).trim();
          await page.locator(rSel).first().click({ timeout: 5000 }).catch(() => {});
          await page.waitForTimeout(350);
        } else if (reset === 'reload') {
          await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 60000 });
          if (cfg.waitSelector) await page.locator(cfg.waitSelector).first().waitFor({ state: 'visible', timeout: 30000 });
          await waitForReady(page, cfg, theme + '/' + vp.name + ' (reset reload)');
        }
      }
      const video = motionHere && motion.mode === 'video' ? page.video() : null;
      await context.close();
      if (video) {
        const videoPath = cfg.motionDir + '/screen.webm';
        await fs.mkdir(cfg.motionDir, { recursive: true });
        await video.saveAs(videoPath);
        motion.video = videoPath;
        console.log('motion video -> ' + videoPath);
      }
    }
  }
  console.log('__MANIFEST__' + JSON.stringify({ captured: captured, probes: probes, errors: errors, paused: cfg.pauseMode ? true : false, full_page: Boolean(cfg.fullPage) && !cfg.pauseMode, motion: motion }));
} finally { await browser.close(); }
"""


def _default_src():
    """Where the timed-navigation detection looks when the user did not name a folder."""
    for candidate in ("src", "app", "pages", "components", "lib"):
        if os.path.isdir(candidate):
            return candidate
    return "."


# ---------- optional motion recording (off / video / filmstrip / gif / apng) ----------

MOTION_MODES = ("off", "video", "filmstrip", "gif", "apng")
MOTION_FRAMES = 8
MOTION_INTERVAL_MS = 250
MOTION_GIF_MS = 120


def _motion_dir(root, label):
    return os.path.join(rd(root, label), "motion")


def _compose_filmstrip(paths, out_path, gap=2, background=(16, 17, 21)):
    """One image: the frames side by side, each scaled to the same height."""
    from PIL import Image
    images = [Image.open(path).convert("RGB") for path in paths]
    height = min(image.height for image in images)
    scaled = [image.resize((max(1, round(image.width * height / image.height)), height), Image.LANCZOS)
              for image in images]
    width = sum(image.width for image in scaled) + gap * (len(scaled) - 1)
    strip = Image.new("RGB", (width, height), background)
    x = 0
    for image in scaled:
        strip.paste(image, (x, 0))
        x += image.width + gap
    strip.save(out_path, optimize=True)
    return out_path


def _compose_animation(paths, out_path, duration_ms=MOTION_GIF_MS, animated_png=False):
    """An animated GIF or APNG from the frames, both through Pillow."""
    from PIL import Image
    images = [Image.open(path).convert("RGB") for path in paths]
    if animated_png:
        images[0].save(out_path, format="PNG", save_all=True, append_images=images[1:],
                       duration=duration_ms, loop=0)
    else:
        images[0].save(out_path, format="GIF", save_all=True, append_images=images[1:],
                       duration=duration_ms, loop=0)
    return out_path


def _compose_motion(root, label, payload, mode):
    """Turn what the browser recorded into one file in rounds/<label>/motion/, or say why it could not."""
    mode = (mode or "off").strip().lower()
    if mode == "off":
        return ""
    motion = payload.get("motion") or {}
    if mode == "video":
        path = motion.get("video") or ""
        if not path or not os.path.exists(path):
            print("motion : video was not recorded (Playwright wrote no file); the still captures are unaffected",
                  file=sys.stderr)
            return ""
        print(f"motion : {os.path.relpath(path, root)} (Playwright recordVideo)")
        return path
    frames = [path for path in (motion.get("frames") or []) if os.path.exists(path)]
    if not frames:
        print("motion : no frames were captured; the still captures are unaffected", file=sys.stderr)
        return ""
    if not _has_pillow():
        print("motion : Pillow is required for filmstrip/gif/apng; install it with `pip install pillow`. "
              "The still captures are unaffected.", file=sys.stderr)
        return ""
    out_dir = _motion_dir(root, label)
    os.makedirs(out_dir, exist_ok=True)
    if mode == "filmstrip":
        path = _compose_filmstrip(frames, os.path.join(out_dir, "filmstrip.png"))
    elif mode == "gif":
        path = _compose_animation(frames, os.path.join(out_dir, "motion.gif"))
    elif mode == "apng":
        path = _compose_animation(frames, os.path.join(out_dir, "motion.png"), animated_png=True)
    else:
        print(f"motion : unknown mode '{mode}'; use {', '.join(MOTION_MODES)}", file=sys.stderr)
        return ""
    print(f"motion : {os.path.relpath(path, root)} ({len(frames)} frames, {MOTION_INTERVAL_MS}ms apart)")
    return path


def _capture_options(root, label, url, themes, viewports, states, wait_selector, full_page, locale,
                     settle_ms=0, probe=False, pause=False, scroll_steps=0, storage_state=None,
                     load_timeout_ms=DEFAULT_LOAD_TIMEOUT_MS, dom_quiet_ms=DEFAULT_DOM_QUIET_MS,
                     pixel_poll_ms=DEFAULT_PIXEL_POLL_MS, settle_ceiling_ms=DEFAULT_SETTLE_CEILING_MS,
                     motion="off"):
    """Everything the Playwright script needs, plus where the second frames go."""
    out_dir = os.path.abspath(os.path.join(root, "shots", label))
    os.makedirs(out_dir, exist_ok=True)
    return {
        "url": url, "outDir": out_dir, "themes": themes, "viewports": viewports,
        "states": states, "waitSelector": wait_selector,
        "fullPage": bool(full_page), "locale": locale,
        "settleMs": int(settle_ms),
        "probeMs": int(round(TRANSIENT_SECOND_FRAME_DELAY * 1000)) if probe else 0,
        "probeDir": os.path.abspath(os.path.join(root, ".transient_probe", label)),
        "pauseMode": bool(pause),
        "scrollSteps": int(scroll_steps or 0),
        "storageState": os.path.abspath(storage_state) if storage_state else "",
        "loadTimeoutMs": int(load_timeout_ms),
        "domQuietMs": int(dom_quiet_ms),
        "pixelPollMs": int(pixel_poll_ms),
        "settleCeilingMs": int(settle_ceiling_ms),
        "motionMode": (motion or "off").strip().lower(),
        "motionDir": os.path.abspath(_motion_dir(root, label)),
        "motionFrames": MOTION_FRAMES,
        "motionIntervalMs": MOTION_INTERVAL_MS,
    }


NO_BROWSER = re.compile(r"Executable doesn't exist|npx playwright install|browserType.launch", re.I)
NO_BROWSER_MESSAGE = (
    "no browser for playwright. Either download one (`npx playwright install chromium`) or point it at a "
    "Chrome already on the machine: CHROME_PATH=/usr/bin/google-chrome. The capture tries CHROME_PATH first, "
    "then playwright's own channel: 'chrome', then the downloaded Chromium.")

def _run_playwright_capture(options):
    """Run the embedded Playwright script. Returns the manifest it printed: captures, second frames, page errors."""
    if not shutil.which("node"):
        die("Node.js is required for Playwright capture. Install Node.js 18+ and retry.")
    try:
        proc = subprocess.run(["node", "--input-type=module", "-e", _PLAYWRIGHT_CAPTURE, json.dumps(options)],
                              text=True, capture_output=True, timeout=300)
    except subprocess.TimeoutExpired:
        die("Playwright capture timed out after 300 seconds; check the dev server and page load.")
    payload = {"captured": [], "probes": [], "errors": [], "paused": False}
    for line in proc.stdout.splitlines():
        if line.startswith("__MANIFEST__"):
            try:
                payload = json.loads(line[len("__MANIFEST__"):])
            except ValueError:
                pass
        else:
            print(line)
    if proc.returncode:
        details = (proc.stderr or proc.stdout).strip()
        if "Cannot find package 'playwright'" in details or "ERR_MODULE_NOT_FOUND" in details:
            die("Playwright package not found from this project. Run `npm install -D playwright && npx playwright install chromium`.")
        if NO_BROWSER.search(details):
            die(NO_BROWSER_MESSAGE)
        die("Playwright capture failed:\n" + details)
    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)
    return payload


def _probe_for(payload, out_dir):
    """The first second-frame pair whose verdict is a different page, ready for the gate. None when the page holds."""
    for entry in payload.get("probes") or []:
        probe = {
            "base": os.path.join(out_dir, entry.get("file") or ""),
            "probe": entry.get("probe") or "",
            "base_dom": entry.get("baseDom") or {},
            "later_dom": entry.get("laterDom") or {},
        }
        verdict, _info = _runtime_transient_check(probe)
        if verdict == "different-screen":
            return probe
    return None


def cmd_shots(args):
    root, label = args.run_dir, args.label
    cfg = config_for(root) if os.path.exists(os.path.join(root, "config.json")) else {}
    url = getattr(args, "url", None) or cfg.get("url")
    if not url:
        die('no URL configured. First run: start --url "http://localhost:3000" ...')
    if not re.match(r"^https?://", url, re.I):
        die("URL must start with http:// or https://")
    if not shutil.which("node"):
        die("Node.js is required for Playwright capture. Install Node.js 18+ and retry.")
    themes = parse_themes(getattr(args, "themes", None), cfg)
    vp_names = parse_viewports(getattr(args, "viewports", None), cfg)
    viewports = [{"name": name, "width": PROFILES[name][0], "height": PROFILES[name][1]} for name in vp_names]
    states = cfg.get("states") or []
    wait_selector = getattr(args, "wait_selector", None) or cfg.get("wait_selector")
    locale = getattr(args, "locale", None) or cfg.get("locale")
    full_page = bool(getattr(args, "full_page", False) or cfg.get("full_page", False))
    src = getattr(args, "src", None) or cfg.get("src") or _default_src()
    settle_ms = getattr(args, "settle_ms", None) or cfg.get("settle_ms") or 0
    load_timeout_ms = getattr(args, "load_timeout", None) or cfg.get("load_timeout_ms") or DEFAULT_LOAD_TIMEOUT_MS
    dom_quiet_ms = getattr(args, "dom_quiet_ms", None) or cfg.get("dom_quiet_ms") or DEFAULT_DOM_QUIET_MS
    pixel_poll_ms = getattr(args, "pixel_poll_ms", None) or cfg.get("pixel_poll_ms") or DEFAULT_PIXEL_POLL_MS
    settle_ceiling_ms = (getattr(args, "settle_ceiling_ms", None) or cfg.get("settle_ceiling_ms")
                         or DEFAULT_SETTLE_CEILING_MS)
    scroll_steps = getattr(args, "scroll", None)
    if scroll_steps is None:
        scroll_steps = cfg.get("scroll") or 0
    storage_state = getattr(args, "storage_state", None) or cfg.get("storage_state") or ""
    if storage_state:
        if not os.path.isfile(storage_state):
            die(f"storage-state file not found: {storage_state}")
        storage_state = os.path.abspath(storage_state)
    server_wait = not getattr(args, "no_server_wait", False)
    if server_wait:
        started = time.monotonic()
        ready = _dev_server_ready(url, timeout=SERVER_READY_TIMEOUT_S)
        waited = time.monotonic() - started
        if ready:
            print(f"dev server : answered in {waited:.1f}s ({url})")
        else:
            print(f"dev server : no answer after {waited:.1f}s ({url}) - capturing anyway", file=sys.stderr)
    allow_transient = bool(getattr(args, "allow_transient", False))
    auto_hold = not getattr(args, "no_auto_hold", False)
    confirm = not getattr(args, "no_hold_check", False)
    motion_mode = (getattr(args, "motion", None) or (config_for(root) if os.path.exists(os.path.join(root, "config.json")) else {}).get("motion") or "off")
    out_dir = os.path.abspath(os.path.join(root, "shots", label))
    session = _AutoHoldSession(root)
    pause_mode = False
    payload = {"captured": [], "probes": [], "errors": []}

    def options_for(pause=False, probe=False, motion=None):
        # The baseline pass carries the motion mode even when it also asks for a second frame; only a
        # re-capture runs with motion off, so a retry never records twice.
        return _capture_options(root, label, url, themes, viewports, states, wait_selector, full_page,
                                locale, settle_ms=settle_ms, probe=probe, pause=pause,
                                scroll_steps=int(scroll_steps or 0), storage_state=storage_state,
                                load_timeout_ms=int(load_timeout_ms), dom_quiet_ms=int(dom_quiet_ms),
                                pixel_poll_ms=int(pixel_poll_ms), settle_ceiling_ms=int(settle_ceiling_ms),
                                motion=motion_mode if motion is None else motion)

    def recapture():
        """Reload the page and confirm the baseline again: (ok, (verdict, info)) or (False, why)."""
        again = _run_playwright_capture(options_for(pause=pause_mode, probe=True, motion="off"))
        if again.get("errors"):
            return False, "; ".join((again.get("errors") or [])[:2])
        probe = _probe_for(again, out_dir) or _first_probe(again, out_dir)
        if probe is None:
            return False, "the re-capture wrote no second frame"
        verdict, info = _runtime_transient_check(probe)
        return True, (verdict, info)

    try:
        attempt = 0
        while True:
            attempt += 1
            payload = _run_playwright_capture(options_for(pause=pause_mode, probe=confirm))
            if not confirm:
                break
            probe = _probe_for(payload, out_dir)
            if probe is None:
                break
            shot_path = probe["base"]
            gate = _transient_gate(root, cfg, src, probe, allow_transient=allow_transient,
                                   shot_path=shot_path, auto_hold=auto_hold, session=session,
                                   recapture=recapture)
            status = gate.get("status")
            if status == "paused":
                if pause_mode:
                    break
                # the frozen capture is the answer: no second frame to confirm, it would only race the timer
                pause_mode = True
                confirm = False
                print("every shot from here is taken with the page frozen, then released")
                if attempt >= 3:
                    break
                continue
            if status == "held":
                print("re-captured on the held page")
            break
    finally:
        session.revert_all()

    captured_images = payload.get("captured") or []
    if not captured_images:
        captured_images = [
            {"file": f"{theme}/{vp['name']}.png", "theme": theme, "viewport": vp["name"],
             "state": "default", "width": vp["width"], "height": vp["height"]}
            for theme in themes for vp in viewports
        ]

    transient = []
    for entry in payload.get("probes") or []:
        probe = {"base": os.path.join(out_dir, entry.get("file") or ""), "probe": entry.get("probe") or "",
                 "base_dom": entry.get("baseDom") or {}, "later_dom": entry.get("laterDom") or {}}
        verdict, info = _runtime_transient_check(probe)
        transient.append({"image": entry.get("file"), "verdict": verdict, "reason": info.get("reason"),
                          "delay_s": info.get("delay_s")})

    motion_file = _compose_motion(root, label, payload, motion_mode)

    manifest = {
        "label": label, "when": now(), "url": url, "themes": themes,
        "viewports": viewports, "states": [s.get("name") for s in states],
        "language": locale, "capture": "Playwright Chromium",
        "full_page": bool(payload.get("full_page", full_page)),
        "paused": bool(payload.get("paused")),
        "settle_ms": int(settle_ms),
        "images": captured_images,
        "transient": transient,
        "motion": os.path.relpath(motion_file, root) if motion_file else "",
    }
    dump(os.path.join(out_dir, "manifest.json"), manifest)


def _first_probe(payload, out_dir):
    """The first second-frame pair, whatever its verdict (used when a re-capture has to be judged anyway)."""
    for entry in payload.get("probes") or []:
        return {"base": os.path.join(out_dir, entry.get("file") or ""), "probe": entry.get("probe") or "",
                "base_dom": entry.get("baseDom") or {}, "later_dom": entry.get("laterDom") or {}}
    return None


def cmd_size(args):
    from PIL import Image
    path, max_side = args.image, args.max_side
    im = Image.open(path)
    w, h = im.size
    scale = max_side / max(w, h)
    if scale < 1:
        im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    out = path.rsplit(".", 1)[0] + f"@{max(im.size)}.png"
    im.save(out, optimize=True)
    print(f"{path} {w}x{h} -> {out} {im.size[0]}x{im.size[1]}")


# ---------- fingerprints & PHANTOM guard ----------

def _content_fingerprint(png_bytes):
    return hashlib.sha256(png_bytes).hexdigest()


def _file_content_fingerprint(path):
    with open(path, "rb") as fh:
        return _content_fingerprint(fh.read())


def _theme_fingerprints(shots_dir):
    """Map theme -> one content fingerprint over that theme's images (order-independent)."""
    by_theme = {}
    for rel, full in _collect_images(shots_dir):
        parts = re.split(r"[\\/]", rel)
        theme = next((p for p in parts if p in ("light", "dark")), parts[0])
        by_theme.setdefault(theme, []).append(_file_content_fingerprint(full))
    return {t: hashlib.sha256("".join(sorted(v)).encode()).hexdigest() for t, v in by_theme.items()}


def phantom_guard(root, label, kept):
    """True when every shared theme is identical to the kept round: a change that did not land."""
    new_fp = _theme_fingerprints(os.path.join(root, "shots", label))
    old_fp = _theme_fingerprints(os.path.join(root, "shots", kept))
    shared = sorted(set(new_fp) & set(old_fp))
    changed = [t for t in shared if new_fp[t] != old_fp[t]]
    if shared and not changed:
        print(f"PHANTOM: new capture is identical to kept round {kept} \u2014 fix the build/capture before judging")
        return True
    if changed:
        print(f"changed themes vs round {kept}: {', '.join(changed)}")
    else:
        print(f"no matching themes with round {kept}; proceeding")
    return False


# ---------- blind mapping, picks, position-bias watch ----------

def round_number(label):
    m = re.match(r"(\d+)", str(label))
    return int(m.group(1)) if m else None


def mapping_for(label):
    """Odd rounds stage the new capture as A; even rounds stage it as B. Kept is the other folder."""
    n = round_number(label)
    if n is not None and n % 2 == 0:
        return {"A": "kept", "B": "new"}
    return {"A": "new", "B": "kept"}


def picks_path(root):
    return os.path.join(root, "picks.json")


def record_pick(root, label, letter):
    picks = load(picks_path(root), {}) or {}
    picks[str(label)] = letter
    dump(picks_path(root), picks)


def _pick_order(label):
    n = round_number(label)
    return (0, n, str(label)) if n is not None else (1, 0, str(label))


def bias_warning(root):
    """Zero-token bias watch: 3 decided rounds picking the same folder A/B."""
    picks = load(picks_path(root), {}) or {}
    ordered = [picks[k] for k in sorted(picks, key=_pick_order)]
    if len(ordered) >= 3 and len(set(ordered[-3:])) == 1 and ordered[-1] in ("A", "B"):
        return (f"\u26a0\ufe0f possible position bias (3 consecutive picks of folder "
                f"{ordered[-1]}) \u2014 consider a fresh reviewer session")
    return None


# ---------- brief (blind A/B + delta token filter with base theme context + auto upload resize + clipboard) ----------

def _base_rel_for(rel):
    """Map 'light/desktop-state-modal.png' -> 'light/desktop.png'."""
    norm = rel.replace("\\", "/")
    if "/" in norm:
        parent, fname = norm.rsplit("/", 1)
    else:
        parent, fname = "", norm
    stem, ext = os.path.splitext(fname)
    if "-state-" in stem:
        vp_name = stem.split("-state-", 1)[0]
        base_fname = f"{vp_name}{ext}"
        return f"{parent}/{base_fname}" if parent else base_fname
    return norm


def _select_delta_rels(kept_dir, new_dir, keep_base=True):
    """Return (selected_rels, total_count, changed_count, base_ctx_count, skipped_count)."""
    new_map = {rel.replace("\\", "/"): full for rel, full in _collect_images(new_dir)}
    old_map = {rel.replace("\\", "/"): full for rel, full in _collect_images(kept_dir)}
    all_rels = sorted(new_map.keys())
    if len(all_rels) <= 1 or not old_map:
        return all_rels, len(all_rels), len(all_rels), 0, 0

    changed = []
    for rel in all_rels:
        if rel not in old_map:
            changed.append(rel)
        elif _file_content_fingerprint(new_map[rel]) != _file_content_fingerprint(old_map[rel]):
            changed.append(rel)

    if 0 < len(changed) < len(all_rels):
        base_ctx = []
        if keep_base:
            changed_set = set(changed)
            for rel in changed:
                base_rel = _base_rel_for(rel)
                if base_rel in new_map and base_rel not in changed_set and base_rel not in base_ctx:
                    base_ctx.append(base_rel)
        selected = sorted(set(changed) | set(base_ctx))
        skipped = len(all_rels) - len(selected)
        if skipped > 0:
            return selected, len(all_rels), len(changed), len(base_ctx), skipped
    return all_rels, len(all_rels), len(changed), 0, 0


def cmd_brief(args):
    root, label = args.run_dir, args.label
    cfg = config_for(root)
    no_clip = bool(getattr(args, "no_clip", False))
    all_states = bool(getattr(args, "all_states", False))
    strict_delta = bool(getattr(args, "strict_delta", False))
    themes = cfg.get("themes") or list(DEFAULT_THEMES)
    viewports = cfg.get("viewports") or list(DEFAULT_VIEWPORTS)
    upload_root = os.path.join(root, "upload", label)

    if args.compare:
        previous = load(os.path.join(rd(root, args.compare), "verdict.json"))
        criteria = (previous or {}).get("criteria") or cfg.get("criteria") or []
        if not criteria:
            die(f"round {args.compare} has no verdict.json and config has no criteria")

        os.makedirs(rd(root, label), exist_ok=True)
        map_path = os.path.join(rd(root, label), "mapping.json")
        mapping = load(map_path)
        if not mapping:
            mapping = mapping_for(label)
            dump(map_path, mapping)

        kept_shots = os.path.join(root, "shots", args.compare)
        new_shots = os.path.join(root, "shots", label)
        only_rels = None
        skipped_count = 0
        changed_count = 0
        base_ctx_count = 0
        total_count = len(_collect_images(new_shots))
        if not all_states:
            selected_rels, total_count, changed_count, base_ctx_count, skipped_count = _select_delta_rels(
                kept_shots, new_shots, keep_base=not strict_delta,
            )
            if skipped_count > 0:
                only_rels = selected_rels

        src_for = {"kept": kept_shots, "new": new_shots}
        dir_a = os.path.join(upload_root, "A")
        dir_b = os.path.join(upload_root, "B")
        _prepare_upload_dir(src_for[mapping["A"]], dir_a, only_rels=only_rels)
        _prepare_upload_dir(src_for[mapping["B"]], dir_b, only_rels=only_rels)

        mapping_meta = dict(mapping)
        mapping_meta["staged_count"] = total_count - skipped_count
        mapping_meta["changed_count"] = changed_count if skipped_count > 0 else total_count
        mapping_meta["base_context_count"] = base_ctx_count
        mapping_meta["skipped_unchanged"] = skipped_count
        dump(map_path, mapping_meta)

        template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "compare.md"), encoding="utf-8").read()
        out = os.path.join(rd(root, label), "prompt-compare.md")
        body = (template
                .replace("{{SCREEN}}", cfg.get("screen", "the page"))
                .replace("{{CRITERIA}}", "\n".join(f"- **{c}**" for c in criteria))
                .replace("{{SETTLED}}", format_settled(cfg)))
        open(out, "w", encoding="utf-8").write(body)
        copied = False if no_clip else _clip_copy(body)
        print(f"prompt   : {out}" + ("  [copied to clipboard]" if copied else ""))
        if skipped_count > 0:
            ctx_note = f" + {base_ctx_count} base context" if base_ctx_count else ""
            print(f"delta    : staged {total_count - skipped_count}/{total_count} capture(s) "
                  f"({changed_count} changed{ctx_note}; skipped {skipped_count} unchanged; "
                  f"pass --strict-delta or --all-states to override)")
        print(f"folder A : {os.path.abspath(dir_a)}/   (blind, sides alternated per round, resized <=1100px)")
        print(f"folder B : {os.path.abspath(dir_b)}/   (blind, sides alternated per round, resized <=1100px)")
        print(f"then     : {nxt('finish', root, f'{label} --compare --clip')}")
    else:
        template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "score.md"), encoding="utf-8").read()
        os.makedirs(rd(root, label), exist_ok=True)
        if cfg.get("missing") or not cfg.get("criteria"):
            print("WARNING: no criteria on record, so the rubric in this prompt is empty.", file=sys.stderr)
        src_label = getattr(args, "shots_label", None) or label
        _prepare_upload_dir(os.path.join(root, "shots", src_label), upload_root)
        out = os.path.join(rd(root, label), "prompt.md")
        themes_summary = f"{', '.join(themes)} ({', '.join(viewports)})"
        body = (template
                .replace("{{SCREEN}}", cfg.get("screen", "the page"))
                .replace("{{PRODUCT}}", cfg.get("product", "(describe the web app in one line here)"))
                .replace("{{THEMES}}", themes_summary)
                .replace("{{CRITERIA}}", "\n".join(f"- **{c}**: " for c in cfg.get("criteria", [])) or "(three to five criteria)")
                .replace("{{SETTLED}}", format_settled(cfg)))
        open(out, "w", encoding="utf-8").write(body)
        copied = False if no_clip else _clip_copy(body)
        print(f"prompt : {out}" + ("  [copied to clipboard]" if copied else ""))
        print(f"attach : all images in {os.path.abspath(upload_root)}/  (resized <=1100px)")
        print(f"then   : {nxt('finish', root, f'{label} --clip')}")


# ---------- optional --api reviewer (stdlib only) with model-family guard ----------

ORCH_FAMILY = {
    "gemini": "google", "antigravity": "google", "agy": "google",
    "openai": "openai", "codex": "openai", "chatgpt": "openai",
    "claude": "anthropic", "claude-code": "anthropic", "opus": "anthropic", "sonnet": "anthropic",
}


REVIEWER_MODES = ("manual", "api", "subagent")

# The order the skill prefers when more than one vision key is set.
API_PROVIDER_ENV = (
    ("gemini", "GEMINI_API_KEY"),
    ("openai", "OPENAI_API_KEY"),
    ("openrouter", "OPENROUTER_API_KEY"),
)


def _detect_api_providers():
    """(provider, env var) for every vision key that is set, in the order the skill prefers them."""
    return [(provider, var) for provider, var in API_PROVIDER_ENV if (os.environ.get(var) or "").strip()]


def _resolve_api_provider(explicit):
    """Provider for reviewer_mode=api: --api wins, else whichever API key is in the environment.

    reviewer_mode=api must never degrade into a mode that silently does nothing: with no key and no
    --api it stops with an actionable message instead of printing the manual paste instructions.
    """
    if explicit:
        return explicit
    detected = _detect_api_providers()
    if not detected:
        die("reviewer_mode=api needs a vision API key: set GEMINI_API_KEY, OPENAI_API_KEY or "
            "OPENROUTER_API_KEY, pass --api gemini|openai|openrouter, or switch to "
            "--reviewer-mode manual|subagent. Nothing was captured or judged.")
    provider, env_var = detected[0]
    if len(detected) > 1:
        others = ", ".join(name for _, name in detected)
        print(f"reviewer_mode api: several keys are set ({others}); using {provider} ({env_var}). "
              "Pass --api to pick another.")
    else:
        print(f"reviewer_mode api: using {provider} ({env_var}).")
    return provider

def _call_vision_api(provider, prompt_text, image_entries, model=None, api_url=None):
    provider = provider.lower()
    orch = os.environ.get("HILLCLIMB_ORCHESTRATOR", "").strip().lower()
    if orch and ORCH_FAMILY.get(orch) == ORCH_FAMILY.get(provider):
        die(f"--api {provider} refused: HILLCLIMB_ORCHESTRATOR={orch} means the judge would share "
            "the builder's model family, which is the bias this skill exists to prevent. "
            "Pick a judge from a different maker, or unset HILLCLIMB_ORCHESTRATOR if that is wrong.")
    if provider == "gemini" and not orch:
        print("note: --api gemini - if the orchestrator agent is Gemini (e.g. Antigravity), this judge "
              "shares the builder's model; prefer --api openai/openrouter, or set "
              "HILLCLIMB_ORCHESTRATOR=gemini to make the script enforce it.")
    if provider == "gemini":
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            die("GEMINI_API_KEY environment variable is not set")
        mdl = model or os.environ.get("HILLCLIMB_API_MODEL", "gemini-2.5-flash")
        url = api_url or f"https://generativelanguage.googleapis.com/v1beta/models/{mdl}:generateContent?key={key}"
        parts = [{"text": prompt_text}]
        for tag, path in image_entries:
            if tag:
                parts.append({"text": f"[Image: {tag}]"})
            with open(path, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode("ascii")
            mime = "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png"
            parts.append({"inline_data": {"mime_type": mime, "data": b64}})
        payload = {"contents": [{"parts": parts}]}
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
        except Exception as exc:
            die(f"Gemini API call failed: {exc}")

    elif provider in ("openai", "openrouter"):
        key = os.environ.get("OPENROUTER_API_KEY") if provider == "openrouter" else (
            os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENROUTER_API_KEY")
        )
        if not key:
            die("set OPENAI_API_KEY or OPENROUTER_API_KEY to use --api openai/openrouter")
        default_url = ("https://openrouter.ai/api/v1/chat/completions"
                       if (provider == "openrouter" or not os.environ.get("OPENAI_API_KEY"))
                       else "https://api.openai.com/v1/chat/completions")
        url = api_url or os.environ.get("HILLCLIMB_API_URL", default_url)
        mdl = model or os.environ.get("HILLCLIMB_API_MODEL", "gpt-4o-mini")
        content = [{"type": "text", "text": prompt_text}]
        for tag, path in image_entries:
            if tag:
                content.append({"type": "text", "text": f"[Image: {tag}]"})
            with open(path, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode("ascii")
            mime = "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png"
            content.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}})
        payload = {"model": mdl, "messages": [{"role": "user", "content": content}]}
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
                                     method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
        except Exception as exc:
            die(f"Vision API call failed: {exc}")
    else:
        die(f"unknown --api provider '{provider}'; use gemini, openai, or openrouter")


# ---------- save / diff / skeptic ----------

def extract_json(text):
    blocks = re.findall(r"```json\s*(.*?)```", text, re.S) or re.findall(r"```\s*(\{.*?\})\s*```", text, re.S)
    candidate = blocks[-1] if blocks else text
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        start, end = candidate.find("{"), candidate.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(candidate[start:end + 1])
            except json.JSONDecodeError:
                pass
    return None


def validate_scores(doc, criteria):
    problems = []
    scores = doc.get("scores") or {}
    if "overall" not in scores:
        problems.append("no overall score in scores")
    for name in criteria:
        if name not in scores:
            problems.append(f"missing criterion score: {name}")
    for name, value in scores.items():
        if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 10:
            problems.append(f'score "{name}" is not a whole number 0-10: {value!r}')
    for finding in doc.get("findings") or []:
        if not finding.get("evidence"):
            problems.append("a finding has no evidence")
    return problems


def cmd_save(args):
    root, label = args.run_dir, args.label
    if getattr(args, "clip", False):
        text = _clip_paste()
    elif args.reply and args.reply != "-":
        text = open(args.reply, encoding="utf-8").read()
    else:
        text = sys.stdin.read()

    fname = "reply-compare.txt" if args.compare else "reply.txt"
    raw = os.path.join(rd(root, label), fname)
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    open(raw, "w", encoding="utf-8").write(text)
    doc = extract_json(text)
    if doc is None:
        vfile = "compare-verdict.json" if args.compare else "verdict.json"
        dump(os.path.join(rd(root, label), vfile),
             {"complete": False, "reason": "no parseable JSON block in the reply", "saved": now()})
        print("PENDING: the reply had no JSON block. Ask for the template's Output block verbatim.")
        sys.exit(PENDING)
    cfg = config_for(root)
    if args.compare:
        previous = load(os.path.join(rd(root, args.compare), "verdict.json"))
        criteria = (previous or {}).get("criteria") or cfg.get("criteria") or []
        if not criteria:
            die(f"round {args.compare} is not complete and config has no criteria; cannot compare")
        better = doc.get("better") or {}
        problems = [f"missing {k}" for k in criteria + ["overall"] if k not in better]
        bad = {k: v for k, v in better.items() if v not in ("A", "B", "same")}
        if bad:
            problems.append(f"labels must be A, B or same: {bad}")
        if problems:
            dump(os.path.join(rd(root, label), "compare-verdict.json"),
                 {"complete": False, "reason": "; ".join(problems), "saved": now()})
            print("PENDING: " + "; ".join(problems))
            sys.exit(PENDING)
        regressions = doc.get("regressions") or []
        bad_reg = [r for r in regressions
                   if not isinstance(r, dict)
                   or r.get("worse_in") not in ("A", "B")
                   or not str(r.get("evidence") or "").strip()
                   or not str(r.get("what") or "").strip()]
        if bad_reg:
            dump(os.path.join(rd(root, label), "compare-verdict.json"),
                 {"complete": False, "reason": "regression missing evidence", "saved": now()})
            print("PENDING: regression missing evidence \u2014 re-ask with the same images")
            sys.exit(PENDING)
        mapping = load(os.path.join(rd(root, label), "mapping.json")) or {"A": "kept", "B": "new"}
        side = mapping["A"] if better["overall"] == "A" else mapping["B"] if better["overall"] == "B" else "same"
        verdict = {
            "complete": True, "kind": "compare", "against": args.compare,
            "criteria": criteria, "better": better, "better_overall": side,
            "mapping": mapping, "why": doc.get("why", ""), "regressions": regressions,
            "saved": now(),
        }
        dump(os.path.join(rd(root, label), "compare-verdict.json"), verdict)
        record_pick(root, label, better["overall"])
        print(f"blind pick: {side} (A was {mapping['A']}, B was {mapping['B']})")
        if doc.get("regressions"):
            for r in doc["regressions"]:
                print(f"  regression in {r.get('worse_in')}: {r.get('evidence')} - {r.get('what')}")
        return
    criteria = cfg.get("criteria") or [k for k in (doc.get("scores") or {}) if k != "overall"]
    problems = validate_scores(doc, criteria)
    if problems:
        dump(os.path.join(rd(root, label), "verdict.json"),
             {"complete": False, "reason": "; ".join(problems), "saved": now()})
        print("PENDING: " + "; ".join(problems))
        sys.exit(PENDING)
    verdict = {
        "complete": True, "kind": "score", "criteria": criteria,
        "scores": doc["scores"], "verdict": doc.get("verdict", ""),
        "findings": doc.get("findings", []), "strengths": doc.get("strengths", []),
        "saved": now(),
    }
    dump(os.path.join(rd(root, label), "verdict.json"), verdict)
    high = [f for f in verdict["findings"] if f.get("severity") == "high"]
    table = ", ".join(f"{k} {v}" for k, v in verdict["scores"].items())
    print(f"round {label}: {table} | {len(verdict['findings'])} findings ({len(high)} high)")
    if verdict["verdict"]:
        print(f'  "{verdict["verdict"]}"')


def complete(root, label, kind="score"):
    name = "verdict.json" if kind == "score" else "compare-verdict.json"
    v = load(os.path.join(rd(root, label), name))
    if not v or not v.get("complete"):
        return None
    return v


def cmd_diff(args):
    root = args.run_dir
    compare = complete(root, args.new, "compare")
    if not compare:
        die(f"round {args.new} has no finished blind comparison: decision pending", PENDING)
    better = compare.get("better") or {}
    mapping = compare.get("mapping") or {"A": "new", "B": "kept"}
    new_letter = "A" if mapping.get("A") == "new" else "B"
    pick = better.get("overall")
    regressions = compare.get("regressions") or []
    for r in regressions:
        print(f"regression worse in {r.get('worse_in')}: {r.get('evidence')} - {r.get('what')}")
    blocking = [r for r in regressions if r.get("worse_in") == new_letter]
    print(f"blind pick: {pick} (the new capture is folder {new_letter})")

    if pick == "same":
        _skeptic_next(root, args.new, "same", None)
        return
    if pick == new_letter and len(blocking) == 1:
        r = blocking[0]
        _skeptic_next(root, args.new, "single-regression",
                      f"{r.get('worse_in')}: {r.get('evidence')} - {r.get('what')}")
        return
    if pick == new_letter and not blocking:
        print("PASS: reviewer picked the new capture and named no regression in it -> keep")
        return
    if blocking:
        print(f"FAIL: a named regression is in the new capture ({new_letter}) -> revert")
    else:
        print("FAIL: reviewer picked the kept capture -> revert")
    sys.exit(1)


def _skeptic_next(root, label, case, regression_text):
    template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "skeptic.md"),
                    encoding="utf-8").read()
    cfg = config_for(root)
    if case == "same":
        question = ("You compared these captures of the same web page and called them equivalent. "
                    "Look harder: is there a concrete difference that matters to a real user? "
                    "Name it with evidence, or reply `nothing concrete` (leave `confirmed` empty).")
    else:
        question = ("You named one regression in the newer capture: " + (regression_text or "") +
                    ". Confirm it with evidence, or retract it and say precisely why.")
    body = (template.replace("{{SCREEN}}", cfg.get("screen", "the page"))
            .replace("{{QUESTION}}", question))
    out = os.path.join(rd(root, label), "skeptic-prompt.md")
    open(out, "w", encoding="utf-8").write(body)
    compare = load(os.path.join(rd(root, label), "compare-verdict.json")) or {}
    compare["skeptic_pending"] = True
    dump(os.path.join(rd(root, label), "compare-verdict.json"), compare)
    print(f"skeptic prompt: {out}")
    for folder in ("A", "B"):
        print(f"folder {folder} : {os.path.abspath(os.path.join(root, 'upload', label, folder))}/")
    print(f"then: {nxt('finish', root, f'{label} --skeptic reply-{label}s.txt')}")


def cmd_skeptic(root, label, reply_path):
    compare = complete(root, label, "compare")
    if not compare:
        die(f"round {label} has no finished blind comparison to follow up", PENDING)
    better = compare.get("better") or {}
    pick = better.get("overall")
    case = "same" if pick == "same" else "single-regression"

    text = _clip_paste() if reply_path == "__CLIP__" else open(reply_path, encoding="utf-8").read()
    open(os.path.join(rd(root, label), "skeptic-reply.txt"), "w", encoding="utf-8").write(text)
    doc = extract_json(text)
    if doc is None:
        dump(os.path.join(rd(root, label), "skeptic-verdict.json"),
             {"complete": False, "reason": "no parseable JSON block in the skeptic reply", "saved": now()})
        print("PENDING: the skeptic reply had no JSON block. Ask for the template's Output block verbatim.")
        sys.exit(PENDING)
    confirmed = [c for c in (doc.get("confirmed") or []) if isinstance(c, dict)]
    retracted = [r for r in (doc.get("retracted") or []) if isinstance(r, dict)]
    bad = ([c for c in confirmed if not str(c.get("evidence") or "").strip() or not str(c.get("what") or "").strip()]
           + [r for r in retracted if not str(r.get("evidence") or "").strip() or not str(r.get("why") or "").strip()])
    if bad:
        dump(os.path.join(rd(root, label), "skeptic-verdict.json"),
             {"complete": False, "reason": "skeptic evidence missing", "saved": now()})
        print("PENDING: skeptic evidence missing \u2014 re-ask with the same images")
        sys.exit(PENDING)

    dump(os.path.join(rd(root, label), "skeptic-verdict.json"),
         {"complete": True, "case": case, "confirmed": confirmed, "retracted": retracted,
          "notes": doc.get("notes", ""), "saved": now()})

    if case == "same":
        if confirmed:
            print("revert: the skeptic confirmed a regression in the newer capture")
            for c in confirmed:
                print(f"  - {c.get('evidence')}: {c.get('what')}")
        else:
            print("clean same: the skeptic named nothing concrete -> revert (tie rule)")
        decision = "reverted"
    elif confirmed:
        print("revert: the skeptic confirmed the named regression")
        for c in confirmed:
            print(f"  - {c.get('evidence')}: {c.get('what')}")
        decision = "reverted"
    else:
        print("keep: the skeptic retracted the only regression; the pick for the new capture stands")
        for r in retracted:
            print(f"  - retracted {r.get('evidence')}: {r.get('why')}")
        decision = "kept"

    compare["skeptic"] = {"case": case, "confirmed": confirmed, "retracted": retracted,
                          "notes": doc.get("notes", "")}
    compare["decision"] = decision
    compare.pop("skeptic_pending", None)
    dump(os.path.join(rd(root, label), "compare-verdict.json"), compare)
    sys.exit(0 if decision == "kept" else 1)


# ---------- orchestration (start / finish / next) ----------

def pick_label(root):
    base = os.path.join(root, "rounds")
    if not os.path.isdir(base):
        return "0"
    if not os.path.exists(os.path.join(base, "0", "verdict.json")):
        return "0"
    n = 1
    while (os.path.exists(os.path.join(base, str(n), "verdict.json")) or
           os.path.exists(os.path.join(base, str(n), "compare-verdict.json"))):
        n += 1
    return str(n)


def last_kept(root, exclude=None):
    base = os.path.join(root, "rounds")
    if not os.path.isdir(base):
        return None
    done = []
    for d in os.listdir(base):
        if not d.isdigit() or d == exclude:
            continue
        c = load(os.path.join(base, d, "compare-verdict.json"), {})
        v = load(os.path.join(base, d, "verdict.json"), {})
        if c.get("decision") == "kept":
            done.append(d)
        elif c.get("decision") == "reverted":
            continue
        elif c.get("complete") and c.get("better_overall") == "new":
            new_letter = "A" if (c.get("mapping") or {}).get("A") == "new" else "B"
            blocking = [r for r in (c.get("regressions") or []) if r.get("worse_in") == new_letter]
            if not blocking:
                done.append(d)
        elif not c and v.get("complete"):
            done.append(d)
    return max(done, key=int) if done else None


def _format_action(cmd):
    return (
        f"\n{_bold('--- ACTION REQUIRED from you (one step) ---')}\n"
        " 1. Open a NEW chat in another model window (a different model, not this agent).\n"
        " 2. Attach the resized images from the folder above, and paste (already on your clipboard!).\n"
        " 3. Copy its reply, then run:\n\n"
        f"    {_bold(cmd)}\n"
    )


def _format_subagent_action(root, label, is_compare, subagent_model):
    """The machine-friendly block a reviewer_mode=subagent run prints instead of the paste instructions."""
    prompt_file = os.path.join(rd(root, label), "prompt-compare.md" if is_compare else "prompt.md")
    reply_file = os.path.join(rd(root, label),
                              "subagent-compare-reply.json" if is_compare else "subagent-reply.json")
    upload_dir = os.path.abspath(os.path.join(root, "upload", label))
    finish_cmd = nxt("finish", root, f"{label} --compare {reply_file}" if is_compare else f"{label} {reply_file}")
    lines = [
        f"\n{_bold('--- SUBAGENT REVIEWER DISPATCH (isolated fresh session) ---')}",
        "  reviewer_mode  : subagent",
        f"  subagent_model : {subagent_model or 'pro'}",
        f"  prompt_file    : {prompt_file}",
    ]
    if is_compare:
        lines.append(f"  folder_A       : {os.path.join(upload_dir, 'A')}")
        lines.append(f"  folder_B       : {os.path.join(upload_dir, 'B')}")
    else:
        lines.append(f"  images_dir     : {upload_dir}")
    lines.extend([
        f"  save_reply_to  : {reply_file}",
        "  isolation_rule : fresh subagent per pass; pass ONLY prompt_file + image paths "
        "(NO code, NO diff, NO round number, NO hints).",
        f"  then           : {_bold(finish_cmd)}\n",
    ])
    return "\n".join(lines)


def cmd_start(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    label_hint = getattr(args, "label", None)
    if not os.path.exists(cfg_path):
        if not (args.screen and args.criteria and (args.url or args.manual)):
            die('first run needs --url "http://localhost:3000", --screen "..." and --criteria "a,b,c" (or --manual).')
        cmd_plan(argparse.Namespace(
            run_dir=root, screen=args.screen, criteria=args.criteria,
            rounds=args.rounds, themes=args.themes, url=args.url,
            viewports=args.viewports, wait_selector=args.wait_selector,
            full_page=args.full_page, locale=getattr(args, "locale", None),
            src=getattr(args, "src", None), settle_ms=getattr(args, "settle_ms", None),
            scroll=getattr(args, "scroll", None),
            storage_state=getattr(args, "storage_state", None),
            reviewer_mode=getattr(args, "reviewer_mode", None),
            subagent_model=getattr(args, "subagent_model", None),
        ))
        print()
    else:
        cfg = load(cfg_path)
        changed = False
        for key, value in (("url", args.url), ("wait_selector", args.wait_selector),
                           ("locale", getattr(args, "locale", None)),
                           ("storage_state", getattr(args, "storage_state", None))):
            if value is not None and cfg.get(key) != value:
                cfg[key] = value
                changed = True
        if args.themes:
            cfg["themes"] = parse_themes(args.themes)
            changed = True
        if args.viewports:
            cfg["viewports"] = parse_viewports(args.viewports)
            changed = True
        if args.full_page and not cfg.get("full_page"):
            cfg["full_page"] = True
            changed = True
        if getattr(args, "reviewer_mode", None):
            cfg["reviewer_mode"] = args.reviewer_mode
            changed = True
        if getattr(args, "subagent_model", None) is not None:
            cfg["subagent_model"] = args.subagent_model
            changed = True
        if getattr(args, "motion", None):
            cfg["motion"] = args.motion
            changed = True
        if changed:
            dump(cfg_path, cfg)

    cfg = load(cfg_path, {})
    eff_reviewer_mode = getattr(args, "reviewer_mode", None) or cfg.get("reviewer_mode") or "manual"
    api_provider = getattr(args, "api", None)
    if eff_reviewer_mode == "api":
        api_provider = _resolve_api_provider(api_provider)
    eff_subagent_model = getattr(args, "subagent_model", None) or cfg.get("subagent_model") or "pro"

    label = str(label_hint or pick_label(root))
    is_final = label == "final"
    is_baseline = label in ("0", "review")

    if not is_final:
        cmd_lint(argparse.Namespace(run_dir=root, path=getattr(args, "lint_path", None) or "src",
                                    strict=bool(getattr(args, "strict", False))))
        print()

    if is_final:
        print("--final: reusing the last kept captures; no new capture")
    elif getattr(args, "manual", False):
        print(f"--manual: using the images already in {os.path.join(root, 'shots', label)}/")
    else:
        cmd_shots(argparse.Namespace(
            run_dir=root, label=label, url=args.url, themes=args.themes,
            viewports=args.viewports, wait_selector=args.wait_selector,
            full_page=args.full_page, locale=getattr(args, "locale", None),
            src=getattr(args, "src", None), settle_ms=getattr(args, "settle_ms", None),
            scroll=getattr(args, "scroll", None),
            storage_state=getattr(args, "storage_state", None),
            no_server_wait=bool(getattr(args, "no_server_wait", False)),
            load_timeout=getattr(args, "load_timeout", None),
            dom_quiet_ms=getattr(args, "dom_quiet_ms", None),
            pixel_poll_ms=getattr(args, "pixel_poll_ms", None),
            settle_ceiling_ms=getattr(args, "settle_ceiling_ms", None),
            allow_transient=bool(getattr(args, "allow_transient", False)),
            no_auto_hold=bool(getattr(args, "no_auto_hold", False)),
            no_hold_check=bool(getattr(args, "no_hold_check", False)),
            motion=getattr(args, "motion", None),
        ))
    print()

    no_clip = args.no_clip or bool(api_provider) or (eff_reviewer_mode in ("subagent", "api"))
    all_states = bool(getattr(args, "all_states", False))
    strict_delta = bool(getattr(args, "strict_delta", False))

    if not is_final and not is_baseline:
        kept = args.kept or last_kept(root, exclude=label)
        if not kept or kept == label:
            die(f"round {label} needs a kept round to compare against; run the baseline first")
        if phantom_guard(root, label, kept):
            sys.exit(PENDING)
        cmd_brief(argparse.Namespace(
            run_dir=root, label=label, compare=kept, no_clip=no_clip,
            all_states=all_states, strict_delta=strict_delta,
        ))
        if api_provider:
            _run_api_compare(root, label, kept, api_provider, args.api_model, args.api_url, fast=True)
            return
        if eff_reviewer_mode == "subagent":
            print(_format_subagent_action(root, label, True, eff_subagent_model))
            return
        print(_format_action(f"{nxt('finish', root, f'{label} --compare --clip')}"))
        return

    shots_label = None
    if is_final:
        shots_label = args.kept or last_kept(root, exclude=label)
        if not shots_label:
            die("--final needs a kept round; run at least one judged round first")
    cmd_brief(argparse.Namespace(
        run_dir=root, label=label, compare=None, no_clip=no_clip,
        shots_label=shots_label, all_states=all_states, strict_delta=strict_delta,
    ))
    if api_provider:
        prompt_path = os.path.join(rd(root, label), "prompt.md")
        prompt_text = open(prompt_path, encoding="utf-8").read()
        imgs = [(rel, full) for rel, full in _collect_images(os.path.join(root, "upload", label))]
        print(f"\ncalling {api_provider} vision API ({len(imgs)} image(s))...")
        reply_text = _call_vision_api(api_provider, prompt_text, imgs, args.api_model, args.api_url)
        reply_file = os.path.join(rd(root, label), "api-reply.txt")
        open(reply_file, "w", encoding="utf-8").write(reply_text)
        cmd_finish(argparse.Namespace(
            run_dir=root, label=label, reply=reply_file, compare=None, clip=False,
            kept=args.kept, fast=False, api=api_provider, api_model=args.api_model, api_url=args.api_url,
            no_clip=True, all_states=all_states, strict_delta=strict_delta,
        ))
        return

    if eff_reviewer_mode == "subagent":
        print(_format_subagent_action(root, label, False, eff_subagent_model))
        return
    print(_format_action(f"{nxt('finish', root, f'{label} --clip')}"))


def _run_api_compare(root, label, kept, provider, model, api_url, fast=False):
    prompt_path = os.path.join(rd(root, label), "prompt-compare.md")
    prompt_text = open(prompt_path, encoding="utf-8").read()
    imgs = []
    for folder in ("A", "B"):
        for rel, full in _collect_images(os.path.join(root, "upload", label, folder)):
            imgs.append((f"folder {folder} / {rel}", full))
    print(f"\ncalling {provider} vision API for blind A/B ({len(imgs)} image(s))...")
    reply_text = _call_vision_api(provider, prompt_text, imgs, model, api_url)
    reply_file = os.path.join(rd(root, label), "api-compare-reply.txt")
    open(reply_file, "w", encoding="utf-8").write(reply_text)
    cmd_save(argparse.Namespace(run_dir=root, label=label, reply=reply_file, compare=kept, clip=False))
    print()
    cmd_diff(argparse.Namespace(run_dir=root, kept=kept, new=label, fast=fast))


def cmd_finish(args):
    root, label = args.run_dir, args.label
    use_clip = bool(getattr(args, "clip", False))
    fast = bool(getattr(args, "fast", False))
    is_compare = args.compare is not None

    if getattr(args, "skeptic", None):
        cmd_skeptic(root, label, args.skeptic)
        return

    if is_compare:
        kept = args.kept or last_kept(root, exclude=label)
        if not kept or kept == label:
            die(f"no kept round to compare round {label} against; pass --kept <round>")
        comp_reply = None if args.compare == "__CLIP__" else args.compare
        if not comp_reply and not use_clip:
            die("give the compare reply file or pass --clip: hc finish <round> --compare --clip")
        cmd_save(argparse.Namespace(run_dir=root, label=label, reply=comp_reply, compare=kept, clip=use_clip and not comp_reply))
        print()
        cmd_diff(argparse.Namespace(run_dir=root, kept=kept, new=label, fast=fast))
        return

    if args.reply or use_clip:
        cmd_save(argparse.Namespace(run_dir=root, label=label, reply=args.reply, compare=None, clip=use_clip and not args.reply))
        print()
    else:
        die("give the reply file or pass --clip: hc finish <round> --clip")

    if label == "final":
        print(f"final score stored: {os.path.join(rd(root, label), 'verdict.json')}")
        print(f"next: {nxt('status', root)}     # then write the final report or run `hc html --open`")
        return
    if label in ("0", "review"):
        print(f"next: {nxt('start', root)}     # change the design, then capture round 1")
        return
    print(f"next: {nxt('start', root)}")


def cmd_next(args):
    root = args.run_dir
    if not os.path.exists(os.path.join(root, "config.json")):
        print(nxt('start', root, '--url "http://localhost:3000" --screen "<page name>" --criteria "visual-hierarchy,responsive-layout,readability"'))
        return
    rounds = os.path.join(root, "rounds")
    labels = os.listdir(rounds) if os.path.isdir(rounds) else []
    pending = []
    for d in sorted(labels):
        v = load(os.path.join(rounds, d, "verdict.json"), {})
        c = load(os.path.join(rounds, d, "compare-verdict.json"), {})
        if v.get("complete") is False or c.get("complete") is False:
            pending.append(d)
    if pending:
        d = pending[0]
        if load(os.path.join(rounds, d, "compare-verdict.json")):
            print(nxt("finish", root, f"{d} --compare --clip") + "   # the last compare reply was missing or refused")
        else:
            print(nxt("finish", root, f"{d} --clip") + "   # the last reply was missing or refused")
        return
    for d in sorted(labels):
        if load(os.path.join(rounds, d, "compare-verdict.json"), {}).get("skeptic_pending"):
            print(nxt("finish", root, f"{d} --skeptic reply-{d}s.txt") + "   # contested round: skeptic follow-up")
            return
    if "0" not in labels or not load(os.path.join(rounds, "0", "verdict.json"), {}).get("complete"):
        print(nxt("start", root))
        return
    label = pick_label(root)
    if not os.path.isdir(os.path.join(root, "shots", label)):
        print(nxt("start", root))
        return
    kept = last_kept(root, exclude=label)
    if kept and kept != label and not os.path.exists(os.path.join(rounds, label, "compare-verdict.json")):
        print(nxt("finish", root, f"{label} --compare --clip"))
        return
    print(nxt("status", root))


# ---------- 0-token framework-agnostic web preflight & design lint ----------

WEB_EXTS = {".html", ".htm", ".css", ".scss", ".sass", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro"}
WEB_SKIP = {"node_modules", ".next", "dist", "build", "coverage", ".git", ".nuxt", ".output", ".svelte-kit", ".web-hillclimb"}
WEB_THEME_WHITELIST = re.compile(r"theme|tokens|variables|tailwind\.config", re.I)

WEB_LINT_CHECKS = [
    ("hidden-focus", re.compile(r"outline\s*:\s*(?:none|0)(?:\s*;|\s*!important)", re.I),
     "Focus outline removed; provide a visible :focus-visible ring."),
    ("fixed-wide-layout", re.compile(r"(?:^|[\s;{])(?:width|min-width)\s*:\s*(?:[4-9]\d{2}|\d{4,})px", re.I),
     "Fixed pixel width >= 400px may overflow mobile viewports; prefer max-width / responsive sizing."),
    ("small-text", re.compile(r"font-size\s*:\s*(?:[0-9]|1[0-1])px\b", re.I),
     "Fixed font-size < 12px hurts readability; verify zoom and responsive typography."),
    ("image-alt", re.compile(r"<img\b(?![^>]*\balt\s*=)[^>]*>", re.I),
     "<img> appears to lack an alt attribute; add descriptive alt or alt=\"\" for decorative imagery."),
]
WEB_MOTION_RE = re.compile(r"@keyframes|transition\s*:|animation\s*:", re.I)
WEB_REDUCED_MOTION_RE = re.compile(r"prefers-reduced-motion|motion-reduce:", re.I)


def _web_files(target):
    if not target or not os.path.exists(target):
        return []
    if os.path.isfile(target):
        return [target] if os.path.splitext(target)[1].lower() in WEB_EXTS else []
    found = []
    for dp, dirs, names in os.walk(target):
        dirs[:] = [d for d in dirs if d not in WEB_SKIP and not d.startswith(".")]
        for name in sorted(names):
            if os.path.splitext(name)[1].lower() in WEB_EXTS:
                found.append(os.path.join(dp, name))
    return found


def cmd_lint(args):
    root = args.run_dir
    path = getattr(args, "path", None) or "src"
    if not os.path.exists(path) and path == "src" and os.path.exists("app"):
        path = "app"
    files = _web_files(path)
    findings = []
    saw_motion = False
    saw_reduced_motion = False

    for fp in files:
        try:
            text = Path(fp).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if WEB_MOTION_RE.search(text):
            saw_motion = True
        if WEB_REDUCED_MOTION_RE.search(text):
            saw_reduced_motion = True
        whitelisted = bool(WEB_THEME_WHITELIST.search(fp))
        lines = text.splitlines()
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith(("//", "/*", "*")):
                continue
            for code, rx, msg in WEB_LINT_CHECKS:
                if whitelisted and code in ("small-text", "fixed-wide-layout"):
                    continue
                if rx.search(line):
                    findings.append((fp, idx, code, "suspect", msg))
        if os.path.splitext(fp)[1].lower() in (".html", ".htm"):
            if 'name="viewport"' not in text and "name='viewport'" not in text:
                findings.append((fp, 1, "viewport-meta", "suspect",
                                 "HTML entry point missing <meta name=\"viewport\"> tag."))

    if saw_motion and not saw_reduced_motion:
        findings.append((path, 0, "reduced-motion", "warning",
                         "animations/transitions found without prefers-reduced-motion / motion-reduce handling."))

    suspects = [f for f in findings if f[3] == "suspect"]
    warnings = [f for f in findings if f[3] != "suspect"]
    if findings:
        print(f"lint: {len(files)} web file(s), {len(suspects)} suspect(s), {len(warnings)} warning(s)")
        for fp, lineno, check, level, msg in findings:
            where = f"{fp}:{lineno}" if lineno else fp
            print(f"  [{level:<7}] {check:<17} {where}")
            print(f"            {msg}")
    else:
        print(f"lint OK: checked {len(files)} web file(s), no suspects.")

    dump(os.path.join(root, "lint.json"), {
        "path": path, "files": len(files), "suspects": len(suspects),
        "findings": [{"file": fp, "line": lineno, "check": check, "level": level, "message": msg}
                     for fp, lineno, check, level, msg in findings],
        "saved": now(),
    })
    if getattr(args, "strict", False) and suspects:
        die(f"lint --strict: {len(suspects)} suspect(s); fix them before capturing", 1)


def cmd_preflight(args):
    target = args.target
    files = _web_files(target)
    if not files:
        die(f"preflight: no web files found under {target}")
    issues = []
    for fp in files:
        text = Path(fp).read_text(encoding="utf-8", errors="ignore")
        for idx, line in enumerate(text.splitlines(), 1):
            for code, rx, msg in WEB_LINT_CHECKS:
                if rx.search(line):
                    issues.append((fp, idx, code, msg))
        if os.path.splitext(fp)[1].lower() in (".html", ".htm"):
            if 'name="viewport"' not in text and "name='viewport'" not in text:
                issues.append((fp, 1, "viewport-meta", "HTML entry point has no viewport meta tag."))

    for finding in _transient_findings(_TransientIndex(files)):
        nav_path, nav_line, _nav_kind = finding["nav"]
        issues.append((nav_path, nav_line, "transient-screen", _transient_issue_text(finding)))

    if not issues:
        print(f"preflight OK: checked {len(files)} web file(s), 0 heuristic warnings.")
        return
    print(f"preflight: {len(issues)} heuristic warning(s) across {len(files)} file(s):\n")
    for path, lineno, code, msg in issues:
        print(f"  [{code:<17}] {path}:{lineno}")
        for detail in msg.splitlines():
            print(f"                     {detail}")
    if args.strict:
        sys.exit(1)


# ---------- transient screens: repo-wide detection (0 tokens) ----------

# A transient screen navigates away on its own: a splash, an intro, an OTP or success redirect, or an auth guard
# that pushes the login route once the session resolves. The timer and the navigation routinely live in different
# files (a hook arms the timer, the page navigates on the state it returns), so detection indexes the whole repo
# and connects the two by the names they share. All local: no model calls, no new dependencies.

TRANSIENT_TIMER_PATTERNS = [
    ("setTimeout", re.compile(r"\bsetTimeout\s*\(")),
    ("setInterval", re.compile(r"\bsetInterval\s*\(")),
    ("requestAnimationFrame", re.compile(r"\brequestAnimationFrame\s*\(")),
    ("animation end", re.compile(r"\b(onAnimationComplete|onTransitionEnd|animationend|transitionend)\b")),
    ("sleep", re.compile(r"\b(?:await\s+)?(?:sleep|delay)\s*\(\s*\d")),
    ("meta refresh", re.compile(r"http-equiv\s*=\s*[\"']?refresh", re.I)),
]

TRANSIENT_NAV_PATTERNS = [
    ("router.push", re.compile(r"\brouter\.push\s*\(")),
    ("router.replace", re.compile(r"\brouter\.replace\s*\(")),
    ("navigate", re.compile(r"\bnavigate\s*\(")),
    ("Navigate", re.compile(r"<\s*Navigate\b")),
    ("redirect", re.compile(r"\bredirect\s*\(")),
    ("location", re.compile(r"(?:\bwindow\.)?\blocation(?:\.href)?\s*=|\.location\.(?:assign|replace)\s*\(")),
    ("history", re.compile(r"\bhistory\.(?:pushState|replaceState)\s*\(")),
    ("window.open", re.compile(r"\bwindow\.open\s*\(")),
    ("goto", re.compile(r"\bgoto\s*\(")),
    ("meta refresh", re.compile(r"http-equiv\s*=\s*[\"']?refresh", re.I)),
]

JS_DEF_RE = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?"
    r"(?:function\s*\*?\s*([A-Za-z_$][\w$]*)"
    r"|(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function\b|\()"
    r"|([A-Za-z_$][\w$]*)\s*\([^;{}]*\)\s*\{)"
)
JS_SYMBOL_RE = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function|class|const|let|var)\s+([A-Za-z_$][\w$]*)",
    re.M,
)
JS_EXPORT_LIST_RE = re.compile(r"^\s*export\s*\{([^}]*)\}", re.M)
JS_KEYWORDS = {
    "if", "for", "while", "switch", "catch", "return", "else", "try", "do", "new", "function", "await",
    "typeof", "instanceof", "case", "throw", "delete", "void", "in", "of", "yield", "super", "this",
    "finally", "with", "import", "export", "default", "class", "const", "let", "var", "async",
}
SPLASH_NAME_RE = re.compile(r"splash|intro|onboard|welcome|loading|launch", re.I)


def _js_defs(text):
    """Best-effort `[(name, start_line, end_line)]` for the functions, components and methods in one file."""
    lines = text.splitlines()
    defs = []
    for i, line in enumerate(lines):
        s = line.strip()
        if not s or s.startswith(("//", "/*", "*", "}")):
            continue
        m = JS_DEF_RE.match(s)
        if not m:
            continue
        name = m.group(1) or m.group(2) or m.group(3)
        if not name or name in JS_KEYWORDS:
            continue
        defs.append([name, i + 1, len(lines)])
    for idx in range(len(defs) - 1):
        defs[idx][2] = max(defs[idx][1], defs[idx + 1][1] - 1)
    return [tuple(d) for d in defs]


def _js_symbols(text):
    """Component / hook / class names a file defines or re-exports (the names two files share)."""
    found = set(JS_SYMBOL_RE.findall(text))
    for group in JS_EXPORT_LIST_RE.findall(text):
        for part in group.split(","):
            name = part.strip().split(" as ")[-1].strip()
            if re.match(r"^[A-Za-z_$][\w$]*$", name or ""):
                found.add(name)
    return found


class _TransientIndex:
    """Every source file in the scan, with its timer sites, navigation sites, definitions and symbols."""

    def __init__(self, paths):
        self.files = {}
        for p in paths:
            try:
                with open(p, encoding="utf-8", errors="ignore") as fh:
                    self.files[p] = fh.read()
            except OSError:
                continue
        self.defs = {p: _js_defs(t) for p, t in self.files.items()}
        self.symbols = {p: _js_symbols(t) for p, t in self.files.items()}
        self.defs_by_name = {}
        for p, ds in self.defs.items():
            for name, start, end in ds:
                self.defs_by_name.setdefault(name, []).append((p, start, end))
        self.timers = []
        self.navs = []
        for p, text in self.files.items():
            real = []
            for i, line in enumerate(text.splitlines(), 1):
                s = line.strip()
                if not s or s.startswith(("//", "/*", "*")):
                    continue
                for kind, rx in TRANSIENT_TIMER_PATTERNS:
                    if rx.search(line):
                        real.append((p, i, kind))
                        break
                for kind, rx in TRANSIENT_NAV_PATTERNS:
                    if rx.search(line):
                        self.navs.append((p, i, kind))
                        break
            self.timers.extend(real)
            if not real and SPLASH_NAME_RE.search(os.path.basename(p)):
                # A splash route that navigates without a timer in sight is still timed (plugin, meta tag, guard).
                self.timers.append((p, 1, "splash screen"))
        self.guarded = {p for p, t in self.files.items() if "hillclimbHold" in t or "HILLCLIMB_HOLD" in t}
        self.navs_by_file = {}
        for p, line, kind in self.navs:
            self.navs_by_file.setdefault(p, []).append((line, kind))
        self.timers_by_file = {}
        for p, line, kind in self.timers:
            self.timers_by_file.setdefault(p, []).append((line, kind))

    def enclosing_def(self, path, line):
        """The outermost definition whose body contains `line`, or None."""
        best = None
        for name, start, end in self.defs.get(path, []):
            if start <= line <= end and (best is None or start < best[1]):
                best = (name, start, end)
        return best

    def names_near(self, path, line, stop_after=20):
        """Names defined elsewhere in the repo that this site's code calls or hands around."""
        lines = (self.files.get(path) or "").splitlines()
        enc = self.enclosing_def(path, line)
        start = enc[1] if enc else line
        stop = min(len(lines), max(line, start) + stop_after)
        found = set()
        for raw in lines[start - 1:stop]:
            s = raw.strip()
            if not s or s.startswith("//"):
                continue
            for name in re.findall(r"[A-Za-z_$][\w$]*", s):
                if name in self.defs_by_name:
                    found.add(name)
        if enc:
            found.discard(enc[0])
        return found


def _same_feature(a, b):
    """True when two files sit in the same feature folder (same dir, or one dir nests the other)."""
    da = os.path.dirname(os.path.abspath(a)).split(os.sep)
    db = os.path.dirname(os.path.abspath(b)).split(os.sep)
    if da == db:
        return True
    shorter, longer = (da, db) if len(da) <= len(db) else (db, da)
    if len(shorter) < 2:
        return False
    return longer[:len(shorter)] == shorter


def _transient_findings(index):
    """Timer sites connected to navigation sites: same file, one call hop either way, or a shared symbol.

    One finding per navigation site, carrying the timer's file:line, the navigation's file:line and the link
    between them. Files carrying a hold guard are treated as already held.
    """
    raw = []

    def add(priority, timer, nav, link):
        raw.append((priority, timer, nav, link))

    for path, timers in index.timers_by_file.items():
        if path in index.guarded:
            continue
        navs = index.navs_by_file.get(path)
        if navs:
            timer = timers[0]
            priority = 3 if timer[1] == "splash screen" else 0
            add(priority, (path, timer[0], timer[1]), (path, navs[0][0], navs[0][1]), "same file")

    # One call hop: the timer's file calls a function whose body navigates somewhere else.
    for path, line, kind in index.timers:
        if path in index.guarded:
            continue
        for name in sorted(index.names_near(path, line)):
            for def_path, def_start, def_end in index.defs_by_name.get(name, []):
                if def_path == path or def_path in index.guarded:
                    continue
                navs = [(l, k) for (l, k) in index.navs_by_file.get(def_path, []) if def_start <= l <= def_end]
                if navs:
                    add(1, (path, line, kind), (def_path, navs[0][0], navs[0][1]),
                        f"{os.path.basename(path)}:{line} calls {name}() defined at "
                        f"{os.path.basename(def_path)}:{def_start}")

    # One call hop, the other direction: the navigating code calls something that arms a timer elsewhere.
    for nav_path, nav_line, nav_kind in index.navs:
        if nav_path in index.guarded:
            continue
        for name in sorted(index.names_near(nav_path, nav_line)):
            for def_path, def_start, def_end in index.defs_by_name.get(name, []):
                if def_path == nav_path or def_path in index.guarded:
                    continue
                timers = [(l, k) for (l, k) in index.timers_by_file.get(def_path, []) if def_start <= l <= def_end]
                if timers:
                    add(1, (def_path, timers[0][0], timers[0][1]), (nav_path, nav_line, nav_kind),
                        f"{os.path.basename(nav_path)}:{nav_line} navigates; that code calls {name}() defined at "
                        f"{os.path.basename(def_path)}:{def_start}, which arms the timer")

    # Shared symbol (a hook, a context, a store) inside one feature folder: the hook arms, the page navigates.
    for path, line, kind in index.timers:
        if path in index.guarded:
            continue
        symbols = set(index.symbols.get(path, set()))
        if not symbols:
            continue
        for nav_path, navs in index.navs_by_file.items():
            if nav_path == path or nav_path in index.guarded or not _same_feature(path, nav_path):
                continue
            nav_text = index.files.get(nav_path) or ""
            shared = sorted(s for s in symbols if re.search(r"\b" + re.escape(s) + r"\b", nav_text))
            if shared:
                add(2, (path, line, kind), (nav_path, navs[0][0], navs[0][1]),
                    f"{os.path.basename(path)}:{line} arms the timer; {os.path.basename(nav_path)}:"
                    f"{navs[0][0]} navigates and shares {shared[0]}")

    findings = []
    seen_nav = set()
    for priority, timer, nav, link in sorted(raw, key=lambda r: r[0]):
        if (nav[0], nav[1]) in seen_nav:
            continue
        seen_nav.add((nav[0], nav[1]))
        findings.append({"timer": timer, "nav": nav, "link": link})
    return findings


def _transient_issue_text(finding):
    tp, tl, tk = finding["timer"]
    np, nl, nk = finding["nav"]
    return "\n".join([
        f"timer:    {tk} at {tp}:{tl}",
        f"navigate: {nk} at {np}:{nl}",
        f"link:     {finding['link']}",
        "Auto-navigating/timed screen detected; hold it with a one-line guard in front of the timed "
        f"navigation (`hc hold` writes and reverts it), or start the dev server with HILLCLIMB_HOLD=1 when the "
        "redirect happens on the server.",
    ])


# ---------- transient screen: runtime confirmation (0 tokens) ----------

TRANSIENT_SECOND_FRAME_DELAY = 1.5


def _masked_fingerprint(png_bytes):
    """A fingerprint that ignores a caret, a hover glow and sub-pixel noise. Exact bytes without Pillow."""
    if not png_bytes:
        return ""
    if not _has_pillow():
        return hashlib.sha256(png_bytes).hexdigest()
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(png_bytes)).convert("L")
        w, h = im.size
        top, bottom = int(h * 0.08), int(h * 0.94)
        im = im.crop((0, top, w, max(top + 1, bottom))).resize((64, 64), Image.LANCZOS)
        im = im.point(lambda p: (p // 16) * 16)
        return hashlib.sha256(im.tobytes()).hexdigest()
    except Exception:
        return hashlib.sha256(png_bytes).hexdigest()


def _frame_change_ratio(first, second):
    """Fraction of the content area that differs between two PNG frames, browser chrome masked. None w/o Pillow."""
    if not _has_pillow():
        return None
    try:
        from PIL import Image, ImageChops
        a = Image.open(io.BytesIO(first)).convert("L")
        b = Image.open(io.BytesIO(second)).convert("L")
        if a.size != b.size:
            return 1.0
        w, h = a.size
        top, bottom = int(h * 0.08), int(h * 0.94)
        a, b = a.crop((0, top, w, bottom)), b.crop((0, top, w, bottom))
        diff = ImageChops.difference(a, b).point(lambda p: 255 if p > 14 else 0)
        changed = diff.histogram()[255]
        total = diff.size[0] * diff.size[1]
        return (changed / float(total)) if total else 0.0
    except Exception:
        return None


def _read_bytes(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return b""


def _runtime_transient_check(probe, delay=None):
    """Second frame `delay` seconds after the settled baseline: did the page become a different page?

    Local only - two screenshots, a masked hash compare and the DOM/accessibility snapshots the capture took.
    Returns (verdict, info) with verdict "stable", "same-screen-change" or "different-screen".
    """
    delay = TRANSIENT_SECOND_FRAME_DELAY if delay is None else delay
    base_bytes = _read_bytes(probe.get("base") or "")
    later_bytes = _read_bytes(probe.get("probe") or "")
    base_dom = probe.get("base_dom") or {}
    later_dom = probe.get("later_dom") or {}
    base_fp = _masked_fingerprint(base_bytes)
    later_fp = _masked_fingerprint(later_bytes)
    info = {"base_fingerprint": base_fp, "later_fingerprint": later_fp, "delay_s": delay}
    if not later_bytes:
        info["reason"] = "no second frame was taken"
        return "stable", info
    if later_fp == base_fp:
        info["reason"] = "identical after the delay"
        return "stable", info
    base_sig = tuple(base_dom.get("sig") or ()) or None
    later_sig = tuple(later_dom.get("sig") or ()) or None
    if base_sig is not None and base_sig == later_sig:
        info["reason"] = "the same DOM tree, only pixels moved"
        return "same-screen-change", info
    raw_base_labels = base_dom.get("labels")
    raw_later_labels = later_dom.get("labels")
    base_texts = set(raw_base_labels) if raw_base_labels is not None else None
    later_texts = set(raw_later_labels) if raw_later_labels is not None else None
    ratio = _frame_change_ratio(base_bytes, later_bytes)
    info["change_ratio"] = ratio
    if base_texts and later_texts:
        overlap = len(base_texts & later_texts) / float(max(len(base_texts), len(later_texts)))
        info["text_overlap"] = overlap
        if overlap < 0.5:
            info["reason"] = f"only {overlap:.0%} of the on-screen labels survived"
            return "different-screen", info
        info["reason"] = f"{overlap:.0%} of the labels are still on screen"
        return "same-screen-change", info
    if base_texts is not None and not base_texts and later_texts and len(later_texts) >= 2:
        info["reason"] = "an unlabelled frame became a labelled page"
        return "different-screen", info
    if base_texts is None:
        info["reason"] = "no baseline DOM snapshot (the page was still hydrating)"
        return "same-screen-change", info
    if ratio is not None and ratio >= 0.75:
        info["reason"] = f"{ratio:.0%} of the frame changed and no labels survived"
        return "different-screen", info
    info["reason"] = "the frame changed inside the same page"
    return "same-screen-change", info


# ---------- transient screen: the hold guard, its record, and the revert ----------

AUTO_HOLD_MAX_CANDIDATES = 3
AUTO_HOLD_PAUSE_TIMEOUT = 2.0
AUTO_HOLD_SHORT_TIMER_S = 2.0
AUTO_HOLD_SERVER_WAIT_S = 2.5
# A dev server compiles a route on first request (Next.js especially), so the capture asks for the page
# once and waits for an answer before Playwright opens it: the frame then shows the build the edit made.

HOLD_FLAG = "window.__hillclimbHold"
HOLD_ENV = "HILLCLIMB_HOLD"
JS_HOLD_COND = 'typeof window !== "undefined" && window.__hillclimbHold'
SERVER_HOLD_COND = f'process.env.{HOLD_ENV} === "1"'
HOLD_COMMENT = "/* hillclimb: temporary hold - remove after climb */"
META_HOLD_SECONDS = 3600
JS_DURATION_RE = re.compile(r"(?:setTimeout|setInterval)\s*\([^;]*?,\s*(\d[\d_]*)\s*\)")
JS_DELAY_PROP_RE = re.compile(r"\b(?:delay|duration|timeout|ms)\s*:\s*(\d[\d_]*)")
META_REFRESH_DELAY_RE = re.compile(r"content\s*=\s*[\"']\s*(\d+)")
JS_MS_TAIL_RE = re.compile(r",\s*(\d[\d_]{2,})\s*[,)]")
META_REFRESH_NUMBER_RE = re.compile(r"(content\s*=\s*[\"']\s*)(\d+)")


def _js_duration_seconds(text):
    """The length of the first timer duration in a snippet, in seconds, or None when it is not a literal."""
    match = JS_DURATION_RE.search(text or "")
    if match:
        return float(match.group(1).replace("_", "")) / 1000.0
    match = JS_DELAY_PROP_RE.search(text or "")
    if match:
        return float(match.group(1).replace("_", "")) / 1000.0
    match = JS_MS_TAIL_RE.search(text or "")
    if match:
        # a multi-line setTimeout: the delay is the bare millisecond number after a comma
        return float(match.group(1).replace("_", "")) / 1000.0
    match = META_REFRESH_DELAY_RE.search(text or "")
    if match:
        return float(match.group(1))
    return None


def _timer_seconds(index, finding):
    """How long the timed callback waits before it navigates, read from the source, or None if not literal."""
    path, line = finding["timer"][0], finding["timer"][1]
    lines = (index.files.get(path) or "").splitlines()
    window = " ".join(lines[max(0, line - 1):line + 4])
    return _js_duration_seconds(window)


def _hold_path(root):
    return os.path.join(root, "transient_hold.json")


def _pending_holds(root):
    holds = load(_hold_path(root), [])
    holds = holds if isinstance(holds, list) else []
    return [h for h in holds if not h.get("reverted")]


def _guardable_statement(lines, line_no, meta=False):
    """The statement a hold can wrap, or None when the line is not one plain statement."""
    if not (1 <= line_no <= len(lines)):
        return None
    raw = lines[line_no - 1]
    s = raw.strip()
    if meta:
        return raw if re.search(r"http-equiv\s*=\s*[\"']?refresh", s, re.I) else None
    if not s or s.startswith(("//", "/*", "*", "<", "}")):
        return None
    if not s.endswith((";", ")")):
        return None
    if s.startswith(("else", "case ", "default:", "import ", "export ", "for ", "while ", "do ", "try")):
        return None
    if s.count("(") != s.count(")"):
        return None
    return raw


def _guarded_line(raw, finding):
    """The same statement with a hold in front of it: valid at any depth, and reverted by restoring the line."""
    indent = re.match(r"[ \t]*", raw).group(0)
    statement = raw.strip()
    timer_kind = finding["timer"][2]
    if timer_kind == "meta refresh":
        return META_REFRESH_NUMBER_RE.sub(lambda m: f"{m.group(1)}{META_HOLD_SECONDS}", raw, count=1)
    server_side = bool(re.search(r"\bredirect\s*\(", statement)) and not re.search(r"\brouter\b", statement)
    cond = SERVER_HOLD_COND if server_side else JS_HOLD_COND
    if statement.startswith("return "):
        return f"{indent}if (!({cond})) {statement} {HOLD_COMMENT}\n"
    return f"{indent}if ({cond}) {{ {HOLD_COMMENT} }} else {statement}\n"


def _apply_transient_guard(root, finding, fatal=True):
    """Wrap the timed navigation (or its timer) in a hold, and record it so the run can put the file back."""
    timer_path, timer_line = finding["timer"][0], finding["timer"][1]
    for path, line in ((finding["nav"][0], finding["nav"][1]), (timer_path, timer_line)):
        try:
            with open(path, encoding="utf-8", errors="ignore") as fh:
                lines = fh.read().splitlines(keepends=True)
        except OSError:
            continue
        if any("hillclimbHold" in l or "HILLCLIMB_HOLD" in l for l in lines):
            continue
        raw = _guardable_statement(lines, line, meta=(finding["timer"][2] == "meta refresh"))
        if raw is None:
            continue
        guarded = _guarded_line(raw, finding)
        if guarded.rstrip("\n") == raw.rstrip("\n"):
            continue
        lines[line - 1] = guarded
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("".join(lines))
        record = {
            "id": f"guard:{os.path.abspath(path)}:{line}", "kind": "guard",
            "file": os.path.abspath(path), "line": line,
            "original_line": raw, "guard_line": guarded,
            "timer": [timer_path, timer_line], "timer_kind": finding["timer"][2],
            "nav": [finding["nav"][0], finding["nav"][1]], "link": finding["link"],
            "when": now(), "reverted": False,
        }
        holds = load(_hold_path(root), [])
        holds = holds if isinstance(holds, list) else []
        holds = [h for h in holds if h.get("reverted") or h.get("file") != record["file"]]
        holds.append(record)
        dump(_hold_path(root), holds)
        return record
    if not fatal:
        return None
    die("transient screen: no safe place for a hold guard.\n"
        f"  timer    {timer_path}:{timer_line}\n  navigate {finding['nav'][0]}:{finding['nav'][1]}\n"
        f"  link     {finding['link']}\n"
        "  (a guard is already in that file if `hc status` lists a pending hold: revert it, reload, capture again.)\n"
        "  wrap the timed navigation by hand in "
        f"`if ({JS_HOLD_COND}) {{}} else ...;`, or pass --allow-transient to keep this capture.")


def _revert_hold_record(record):
    """Undo one recorded edit: put the original statement (or meta content) back where the guard sits."""
    path = record.get("file") or ""
    if not path or not os.path.exists(path):
        return path, False
    with open(path, encoding="utf-8", errors="ignore") as fh:
        lines = fh.read().splitlines(keepends=True)
    guard = (record.get("guard_line") or "").rstrip("\n")
    original = record.get("original_line") or ""
    removed = False
    for index, line in enumerate(lines):
        if line.rstrip("\n") != guard:
            continue
        if original:
            lines[index] = original if original.endswith("\n") else original + "\n"
        else:
            del lines[index]
        removed = True
        break
    if removed:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("".join(lines))
    return path, removed


class _AutoHoldSession:
    """Every edit one capture run made, so the run can put the project back exactly as it found it."""

    def __init__(self, root):
        self.root = root
        self.records = []

    def add(self, record):
        if record:
            self.records.append(record)
        return record

    def revert_all(self, verbose=True):
        reverted = []
        for record in self.records:
            if record.get("reverted"):
                continue
            path, removed = _revert_hold_record(record)
            record["reverted"] = True
            record["reverted_at"] = now()
            reverted.append((path, removed))
            if verbose:
                print(f"reverted {path}" + ("" if removed else " (the guard line was not found)"))
        self.persist()
        return reverted

    def persist(self):
        """Write these records back into the run's transient_hold.json, so `hc hold` still knows about them."""
        if not self.records:
            return
        holds = load(_hold_path(self.root), [])
        holds = holds if isinstance(holds, list) else []
        by_id = {h.get("id"): i for i, h in enumerate(holds)}
        for record in self.records:
            if record.get("id") in by_id:
                holds[by_id[record["id"]]] = record
            else:
                holds.append(record)
        dump(_hold_path(self.root), holds)


def _revert_record(root, record):
    """Undo one edit right away (a candidate that did not hold) and mark it reverted in transient_hold.json."""
    if not record or record.get("reverted"):
        return None
    path, removed = _revert_hold_record(record)
    record["reverted"] = True
    record["reverted_at"] = now()
    print(f"auto-hold: reverted {path}" + ("" if removed else " (the guard line was not found)"))
    holds = load(_hold_path(root), [])
    holds = holds if isinstance(holds, list) else []
    for index, existing in enumerate(holds):
        if existing.get("id") == record.get("id"):
            holds[index] = record
    dump(_hold_path(root), holds)
    return path, removed


def _enclosing_symbol(text, line):
    """The function / component a line sits inside (a JS analogue of the enclosing class)."""
    best = None
    for number, raw in enumerate(text.splitlines(), 1):
        if number > line:
            break
        match = JS_DEF_RE.match(raw.strip())
        if match:
            best = match.group(1) or match.group(2) or match.group(3)
    return best


def _candidate_tier(index, finding):
    """How close a timed callback sits to the navigation it causes: 0 same file, 1 same function, 2 a hop away."""
    timer_path, timer_line = finding["timer"][0], finding["timer"][1]
    nav_path, nav_line = finding["nav"][0], finding["nav"][1]
    if os.path.abspath(timer_path) == os.path.abspath(nav_path):
        return 0
    timer_sym = _enclosing_symbol(index.files.get(timer_path) or "", timer_line)
    nav_sym = _enclosing_symbol(index.files.get(nav_path) or "", nav_line)
    if timer_sym and timer_sym == nav_sym:
        return 1
    return 2


def _url_hint(url):
    """The last path segment of the page under review: 'splash' for /splash or /splash.html."""
    try:
        path = urllib.parse.urlparse(url or "").path
    except Exception:
        return ""
    parts = [part for part in path.split("/") if part]
    if not parts:
        return ""
    return os.path.splitext(parts[-1])[0].lower()


def _related_rank(finding, hint):
    """How closely a finding belongs to the page under review: 0 its own file, 1 only a shared file, 2 neither.

    A timer hook shared by two pages (`hooks/useSplash.ts` imported by `app/splash/page.tsx` and
    `app/login/page.tsx`) makes both look alike, so the page whose own file is named after the URL
    has to outrank the neighbour that merely imports the same hook. The navigation side names the
    page that leaves; the timer side may live in a shared hook.
    """
    if not hint:
        return 0
    sides = []
    for key in ("nav", "timer"):
        end = finding.get(key) or []
        path = end[0] if end else ""
        parts = os.path.abspath(path).lower().replace(os.sep, "/").split("/") if path else []
        sides.append(any(hint in part for part in parts))
    if sides[0]:
        return 0
    return 1 if sides[1] else 2


def _rank_transient_candidates(index, findings, limit=AUTO_HOLD_MAX_CANDIDATES, url=None):
    """The callbacks worth trying: the page under review first, then nearest link, at most `limit` of them."""
    hint = _url_hint(url)
    ranked = []
    for order, finding in enumerate(findings):
        item = dict(finding)
        item["tier"] = _candidate_tier(index, finding)
        item["relation"] = _related_rank(finding, hint)
        item["related"] = item["relation"] < 2
        ranked.append((item["relation"], item["tier"], order, item))
    ranked.sort(key=lambda row: (row[0], row[1], row[2]))
    return [row[3] for row in ranked[:limit]]


def _dev_server_ready(url, timeout=AUTO_HOLD_SERVER_WAIT_S):
    """Wait for the dev server to serve the edited module again, so the re-capture sees the guard."""
    if not url:
        return True
    deadline = time.monotonic() + max(timeout, 0.1)
    while True:
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
                if resp.status < 500:
                    return True
        except Exception:
            pass
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.3)


# ---------- transient screen: auto-hold loop (0 tokens) ----------

def _short_timer_hint(seconds):
    return (
        f"pausing would lose the race here: the timer fires about {seconds:g}s after the page is up, and the "
        "pause has to be issued, confirmed and screenshotted inside that window. Three ways out that work: "
        "guard the callback by hand with a one-line hold "
        f"(`if ({JS_HOLD_COND}) {{}} else ...;`), run the dev server with {HOLD_ENV}=1 when the redirect is "
        "server-side, or drive the clock instead of racing it - `page.clock.install()` then `fastForward(ms)` "
        "lands the exact millisecond with no timer running. A server-rendered splash is painted before hydration, "
        "so a plain screenshot at domcontentloaded lands it with no hold at all"
    )


def _auto_hold(root, cfg, src, recapture, session=None, url=None):
    """Find the timed callback, hold it, prove it holds, and hand back a clean baseline.

    Candidates are tried nearest link first (same file, then same function, then a one-hop link), at most
    AUTO_HOLD_MAX_CANDIDATES of them: each one is guarded, the dev server is given a moment, the page is
    reloaded, the route is re-entered and the baseline is captured again and checked after the same delay that
    caught the navigation. A candidate that still navigates is reverted and the next one is tried. When no
    candidate can be guarded, the frame is taken with the page frozen instead.

    Returns (status, detail): "held", "paused", or "stopped" (detail says why).
    """
    cfg = cfg or {}
    index = _TransientIndex(_web_files(src) if os.path.isdir(src) else [src])
    findings = _transient_findings(index)
    if not findings:
        if index.guarded:
            return "stopped", (
                "a hold guard is already in the source, so the running page is still the old build: revert it "
                "(`hc hold --revert`), let the dev server reload, then capture again")
        return "stopped", (
            f"no timer/navigation pair found under {src}, so the auto-navigation cannot be identified and "
            "held: widen --src, or pass --allow-transient to keep this capture")
    candidates = _rank_transient_candidates(index, findings, url=url or cfg.get("url"))
    if any(c.get("related") for c in candidates):
        # the page under review is in this scan: never edit a different page to hold it
        candidates = [c for c in candidates if c.get("related")]
    for candidate in candidates:
        candidate["timer_s"] = _timer_seconds(index, candidate)
    print(f"auto-hold: {len(findings)} timed navigation(s) matched; trying the nearest {len(candidates)}")
    tried = []
    for number, finding in enumerate(candidates, 1):
        record = _apply_transient_guard(root, finding, fatal=False)
        if not record:
            tried.append(f"candidate {number} has no single statement to guard "
                         f"({finding['nav'][0]}:{finding['nav'][1]})")
            continue
        if session is not None:
            session.add(record)
        print(f"auto-hold: candidate {number}/{len(candidates)} - hold at {record['file']}:{record['line']} "
              f"({record['link']})")
        _dev_server_ready(cfg.get("url"))
        ok, detail = recapture()
        if not ok:
            tried.append(f"candidate {number} could not reload into the held page ({detail})")
            _revert_record(root, record)
            continue
        verdict, info = detail
        if verdict == "different-screen":
            tried.append(f"candidate {number} still navigated ({info.get('reason')})")
            print(f"auto-hold: candidate {number} did not hold ({info.get('reason')}); reverting it and trying "
                  "the next")
            _revert_record(root, record)
            continue
        print(f"auto-hold: candidate {number} holds the page ({info.get('reason')})")
        return "held", f"candidate {number}/{len(candidates)} held the page: {record['link']}"

    reason = "; ".join(tried) or "no candidate could be guarded"
    pool = [c for c in candidates if c.get("related", True)] or candidates
    short = [c for c in pool if c.get("timer_s") is not None and c["timer_s"] < AUTO_HOLD_SHORT_TIMER_S]
    if short:
        seconds = min(c["timer_s"] for c in short)
        return "stopped", f"{reason}. {_short_timer_hint(seconds)}"
    print(f"auto-hold: no candidate held ({reason}); falling back to freezing the page for the frame")
    ok, detail = recapture()
    if not ok:
        return "stopped", (f"{reason}. The freeze fallback needs the page back first, and that failed: {detail}")
    return "paused", "captured with the page frozen (Page.setWebLifecycleState) around each shot"


def _transient_gate(root, cfg, src, probe, allow_transient=False, shot_path=None, auto_hold=True,
                    session=None, recapture=None):
    """Confirm the baseline after the fact: a page that walks away on its own gets held, never captured wrong.

    Returns {"status": ..., "detail": ...}: the caller re-captures when the status is "held" or "paused".
    """
    verdict, info = _runtime_transient_check(probe)
    if verdict == "stable":
        return {"status": "stable"}
    if verdict == "same-screen-change":
        print(f"frame moved after {info['delay_s']}s but the page stayed put ({info['reason']})")
        return {"status": "same-screen"}
    print(f"TRANSIENT_SCREEN: a different page appeared {info['delay_s']}s after the baseline "
          f"({info['reason']})", file=sys.stderr)
    if allow_transient:
        print("capturing anyway (--allow-transient)", file=sys.stderr)
        return {"status": "allowed"}
    if not src:
        _drop_shot(shot_path)
        die("transient screen: the page navigated on its own, so this capture would be the destination page, "
            "not the page under review.\n"
            "  re-run with `--src src` (or the page's own folder) so the timed callback is located and held, "
            "or pass --allow-transient to keep this capture.")
    if not auto_hold:
        index = _TransientIndex(_web_files(src) if os.path.isdir(src) else [src])
        findings = _transient_findings(index)
        if not findings:
            _drop_shot(shot_path)
            if index.guarded:
                die("transient screen: a hold guard is already in the source, so the page is still the old "
                    "build.\n  revert it with `hc hold --revert`, let the dev server reload, then capture again.")
            die(f"transient screen: no timer/navigation pair found under {src}, so the auto-navigation cannot "
                "be identified and held.\n  widen --src, or pass --allow-transient to keep this capture.")
        if len(findings) > 1:
            _drop_shot(shot_path)
            lines = "\n".join(
                f"  - timer {f['timer'][0]}:{f['timer'][1]} -> navigate {f['nav'][0]}:{f['nav'][1]} ({f['link']})"
                for f in findings)
            die("transient screen: several timed navigations match, so none was guarded:\n" + lines +
                "\n  narrow --src to the page's own folder, or pass --allow-transient.")
        record = _apply_transient_guard(root, findings[0])
        _drop_shot(shot_path)
        die(f"transient screen held: hold inserted at {record['file']}:{record['line']}\n"
            f"  timer    {record['timer_kind']} at {record['timer'][0]}:{record['timer'][1]}\n"
            f"  navigate {record['nav'][0]}:{record['nav'][1]}\n"
            f"  link     {record['link']}\n"
            "  next: let the dev server reload the page, then capture again.\n"
            f"  cleanup: `hc hold {root} --revert` once the climb is done.")

    if recapture is None:
        _drop_shot(shot_path)
        die("transient screen: no capture path to re-run, so the hold cannot be verified.")
    status, detail = _auto_hold(root, cfg, src, recapture, session=session, url=(cfg or {}).get("url"))
    if status in ("held", "paused"):
        print(f"auto-hold: {detail}")
        return {"status": status, "detail": detail}
    _drop_shot(shot_path)
    die("transient screen: the page navigated on its own and the automatic hold could not stop it.\n"
        f"  {detail}\n"
        "  fix: wrap the timed navigation by hand in a hold, pass --allow-transient to keep this capture, or "
        "pass --no-auto-hold to go back to the step-by-step stop.")


def _drop_shot(path):
    """Remove a capture that would show the destination page instead of the page under review."""
    if not path:
        return
    try:
        os.remove(path)
        print(f"dropped {path}", file=sys.stderr)
    except OSError:
        pass


def cmd_hold(args):
    root = args.run_dir
    holds = load(_hold_path(root), [])
    holds = holds if isinstance(holds, list) else []
    pending = [h for h in holds if not h.get("reverted")]
    if getattr(args, "revert", False):
        if not pending:
            print("hold: nothing to revert")
            return
        for h in pending:
            existed = bool(h.get("file")) and os.path.exists(h["file"])
            path, removed = _revert_hold_record(h)
            h["reverted"] = True
            h["reverted_at"] = now()
            if not existed:
                print(f"hold: {path} is gone; dropping the record", file=sys.stderr)
                continue
            print(f"reverted {path}" + ("" if removed else " (the guard line was not found)"))
        dump(_hold_path(root), holds)
        print("now reload the page once so timed navigation works normally again.")
        return
    if not pending:
        print("hold: no pending transient holds")
        return
    for h in pending:
        print(f"pending hold: {h['file']}:{h['line']}  ({h['when']})")
        print(f"  guard:    {(h.get('guard_line') or '').strip()}")
        print(f"  timer:    {h['timer'][0]}:{h['timer'][1]}")
        print(f"  navigate: {h['nav'][0]}:{h['nav'][1]}  ({h['link']})")
    print(f"revert with `hc hold {root} --revert` once the climb is done (mandatory cleanup).")


# ---------- reporting views (logs + compare-html with Summary Mode, Timeline & Interactive Comparator) ----------

def round_rows(root):
    base = os.path.join(root, "rounds")
    if not os.path.isdir(base):
        return []
    rows = []

    def natural(name):
        if name == "final":
            return (2, 0, name)
        m = re.match(r"(\d+)(.*)$", name)
        return (0, int(m.group(1)), m.group(2)) if m else (1, 0, name)

    for d in sorted(os.listdir(base), key=natural):
        score = load(os.path.join(base, d, "verdict.json"))
        comp = load(os.path.join(base, d, "compare-verdict.json"))
        rows.append({"label": d, "score": score, "compare": comp})
    return rows


def state_of(row):
    if row["score"] and row["score"].get("complete") is False:
        return "pending"
    if row["compare"] and row["compare"].get("complete"):
        c = row["compare"]
        if c.get("skeptic_pending"):
            return "pending"
        if c.get("decision"):
            return c["decision"]
        pick = c.get("better_overall")
        new_letter = "A" if (c.get("mapping") or {}).get("A") == "new" else "B"
        blocking = [r for r in (c.get("regressions") or []) if r.get("worse_in") == new_letter]
        if pick == "new" and blocking:
            return "reverted"
        return {"new": "kept", "kept": "reverted", "same": "reverted"}.get(pick, pick or "?")
    if row["score"] and row["score"].get("complete"):
        return "scored"
    return "empty"


SEV_ORDER = {"high": 0, "medium": 1, "low": 2}


def cmd_logs(args):
    root = args.run_dir
    cfg = config_for(root)
    rows = round_rows(root)
    if args.round:
        rows = [r for r in rows if r["label"] == args.round]
        if not rows:
            die(f"no round {args.round} in {root}")
    if not rows:
        print("no rounds yet")
        return
    criteria = cfg.get("criteria") or next(
        (r["score"]["criteria"] for r in rows if r["score"] and r["score"].get("criteria")), [])

    head = ["round", "state"] + criteria + ["overall", "pick"]
    widths = [max(len(h), 6) for h in head]

    def line(cells):
        return "  ".join(str(c).ljust(w) for c, w in zip(cells, widths))

    print(line(head))
    print("-" * (sum(widths) + 2 * (len(widths) - 1)))
    previous = {}
    for r in rows:
        s = r["score"] if r["score"] and r["score"].get("complete") else {}
        scores = s.get("scores", {})
        cells = [r["label"], state_of(r)]
        is_repeat = bool(r["label"]) and r["label"][-1].isalpha() and r["label"][0].isdigit()
        for c in criteria:
            v = scores.get(c)
            delta = ""
            if not is_repeat and c in previous and isinstance(v, int):
                d = v - previous[c]
                if d:
                    delta = f" ({'+' if d > 0 else ''}{d})"
            cells.append(f"{v if v is not None else '-'}{delta}")
        cells.append(scores.get("overall", "-"))
        cells.append((r["compare"] or {}).get("better_overall", "-"))
        print(line(cells))
        if scores and not is_repeat:
            previous = {k: v for k, v in scores.items() if isinstance(v, int)}
    print(f"budget: {cfg.get('rounds')} rounds")
    warn = bias_warning(root)
    if warn:
        print(warn)
    verbose = not args.round
    print()
    for r in rows:
        if verbose:
            print(f"\n{_bold('round ' + str(r['label']))}  ({state_of(r)})")
        s = r["score"] or {}
        if s.get("verdict"):
            print(f'  "{s["verdict"]}"')
        comp = r["compare"] or {}
        if comp.get("why"):
            print(f'  blind pick {comp.get("better_overall")}: {comp.get("why")}')
        for f in sorted(s.get("findings", []), key=lambda f: SEV_ORDER.get(f.get("severity"), 3)):
            print(f"  [{f.get('severity','?'):<6}] {f.get('criterion','?')}: {f.get('defect','')}")
            print(f"           where: {f.get('evidence','')}")
            print(f"           fix:   {f.get('fix','')}")
        for reg in comp.get("regressions", []):
            print(f"  [regression in {reg.get('worse_in')}] {reg.get('evidence')}: {reg.get('what')}")
        sk = comp.get("skeptic")
        if sk:
            print(f"  skeptic ({sk.get('case')}): {len(sk.get('confirmed') or [])} confirmed, "
                  f"{len(sk.get('retracted') or [])} retracted")
    open_round = None
    for r in rows:
        if state_of(r) in ("kept", "scored") and r["score"] and r["score"].get("findings"):
            open_round = r
    if open_round and not args.round:
        findings = open_round["score"]["findings"]
        if findings:
            print(f"\n{_bold('still open after round ' + str(open_round['label']))}: {len(findings)} finding(s)")


CSS = """
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
body { margin: 0; padding: 24px; font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
       background: #0f1115; color: #e8eaee; max-width: 1440px; margin-inline: auto; }
h1 { font-size: 22px; margin: 0 0 6px; }
h2 { font-size: 14px; text-transform: uppercase; letter-spacing: .07em; color: #9aa3b2; margin: 30px 0 12px; border-bottom: 1px solid #252a34; padding-bottom: 6px; }
h3 { font-size: 15px; margin: 18px 0 8px; color: #d5dae3; }
.meta { color: #9aa3b2; font-size: 13px; margin-bottom: 12px; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 18px; }
.grid.cols3 { grid-template-columns: repeat(3, 1fr); }
figure { margin: 0; background: #171a21; border: 1px solid #252a34; border-radius: 10px; overflow: hidden; }
figure img { display: block; width: 100%; height: auto; background: #000; }
figure img.lb-zoomable { cursor: zoom-in; }
figcaption { padding: 8px 10px; font-size: 12px; color: #9aa3b2; border-bottom: 1px solid #252a34; display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; }
table { border-collapse: collapse; width: 100%; font-size: 14px; background: #171a21; border-radius: 10px; overflow: hidden; }
th, td { text-align: left; padding: 9px 12px; border-bottom: 1px solid #252a34; vertical-align: top; }
th { color: #9aa3b2; font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: .05em; background: #13161c; }
.pill { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; text-transform: uppercase; }
.high { background: #4c1d1d; color: #ffb4b4; } .medium { background: #4a3512; color: #ffd79a; }
.low { background: #1e3547; color: #a8d8ff; }
.kept { background: #12351f; color: #8ff0b0; } .reverted { background: #3b1a1f; color: #ffb0b8; }
.scored, .pending, .empty { background: #23272f; color: #c2c9d4; }
.card { background: #171a21; border: 1px solid #252a34; border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; }
.card b { color: #fff; } .where { color: #8d96a5; font-size: 13px; margin-top: 4px; }
.badge-state { background: #222938; color: #8ab4f8; padding: 2px 7px; border-radius: 6px; font-size: 11px; font-weight: 600; }
.cmp-tabs { display: inline-flex; gap: 4px; }
.cmp-tab { background: #23272f; color: #c2c9d4; border: 1px solid #323846; border-radius: 6px; padding: 2px 8px; font-size: 11px; font-weight: 600; cursor: pointer; }
.cmp-tab.active { background: #2d5be3; border-color: #4c78f5; color: #fff; }
.cmp-pct { font-size: 11px; color: #9aa3b2; }
.cmp-pane { display: none; position: relative; }
.cmp-pane.active { display: block; }
.cmp-slider-wrap { position: relative; overflow: hidden; user-select: none; }
.cmp-slider-wrap .cmp-before { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; clip-path: inset(0 calc(100% - var(--pos, 50%)) 0 0); pointer-events: none; }
.cmp-divider { position: absolute; top: 0; bottom: 0; left: var(--pos, 50%); width: 2px; background: #fff; box-shadow: 0 0 8px rgba(0,0,0,.85); pointer-events: none; transform: translateX(-1px); }
.cmp-divider::after { content: "◀ ▶"; position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); background: rgba(15,17,21,.9); color: #fff; border: 1px solid #fff; border-radius: 999px; font-size: 10px; padding: 3px 6px; white-space: nowrap; }
.cmp-range { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: ew-resize; z-index: 3; }
.cmp-tag { position: absolute; top: 8px; padding: 2px 7px; border-radius: 5px; font-size: 10px; font-weight: 700; background: rgba(15,17,21,.78); color: #fff; pointer-events: none; z-index: 2; }
.cmp-tag.left { left: 8px; } .cmp-tag.right { right: 8px; }
.cmp-hold-wrap { position: relative; cursor: pointer; user-select: none; }
.cmp-hold-wrap .cmp-hold-before { display: none; }
.cmp-hold-wrap.showing-before .cmp-hold-after { display: none; }
.cmp-hold-wrap.showing-before .cmp-hold-before { display: block; }
.cmp-hold-hint { position: absolute; bottom: 8px; left: 50%; transform: translateX(-50%); background: rgba(15,17,21,.82); color: #e8eaee; padding: 3px 10px; border-radius: 999px; font-size: 11px; pointer-events: none; }
.diff-legend { display: flex; gap: 12px; padding: 6px 10px; font-size: 11px; color: #9aa3b2; background: #13161c; border-top: 1px solid #252a34; }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }
.dot-old { background: #ff4b4b; } .dot-new { background: #00d7be; }
#lightbox { display: none; position: fixed; inset: 0; background: rgba(0,0,0,.88); z-index: 9999; align-items: center; justify-content: center; padding: 24px; cursor: zoom-out; }
#lightbox.open { display: flex; }
#lightbox img { max-width: 95vw; max-height: 92vh; border-radius: 8px; box-shadow: 0 10px 40px rgba(0,0,0,.6); }
"""

LIGHTBOX_JS = """
<div id="lightbox" onclick="this.classList.remove('open')"><img id="lb-img" src="" alt="zoom"></div>
<script>
document.querySelectorAll('figure img.lb-zoomable').forEach(img => {
  img.addEventListener('click', () => {
    document.getElementById('lb-img').src = img.src;
    document.getElementById('lightbox').classList.add('open');
  });
});
document.querySelectorAll('.cmp-card').forEach(card => {
  const tabs = card.querySelectorAll('.cmp-tab');
  const panes = card.querySelectorAll('.cmp-pane');
  tabs.forEach(btn => {
    btn.addEventListener('click', () => {
      const mode = btn.dataset.mode;
      tabs.forEach(t => t.classList.toggle('active', t === btn));
      panes.forEach(p => p.classList.toggle('active', p.dataset.mode === mode));
    });
  });
  const range = card.querySelector('.cmp-range');
  const wrap = card.querySelector('.cmp-slider-wrap');
  if (range && wrap) {
    range.addEventListener('input', () => wrap.style.setProperty('--pos', range.value + '%'));
  }
  const hold = card.querySelector('.cmp-hold-wrap');
  if (hold) {
    const showBefore = () => hold.classList.add('showing-before');
    const showAfter = () => hold.classList.remove('showing-before');
    hold.addEventListener('pointerdown', showBefore);
    hold.addEventListener('pointerup', showAfter);
    hold.addEventListener('pointerleave', showAfter);
    hold.addEventListener('pointercancel', showAfter);
  }
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') document.getElementById('lightbox').classList.remove('open');
});
</script>
"""


def _format_capture_title(rel):
    """Turn 'light/desktop-state-filter-modal.png' into ('light', 'desktop · State: filter-modal')."""
    norm = rel.replace("\\", "/")
    parts = norm.split("/")
    theme = parts[0] if len(parts) > 1 else "default"
    stem = os.path.splitext(parts[-1])[0]
    if "-state-" in stem:
        vp, st = stem.split("-state-", 1)
        return theme, f"{vp} · State: {st}"
    return theme, f"{stem} · Base Page"


def _is_climb_complete(rows, budget):
    if "final" in rows:
        return True
    decided = [r for lbl, r in rows.items() if lbl.isdigit() and lbl != "0" and state_of(r) in ("kept", "reverted")]
    return len(decided) >= max(1, int(budget or 4))


def cmd_compare_html(args):
    root = args.run_dir
    all_rows = round_rows(root)
    rows = {r["label"]: r for r in all_rows}
    if not rows:
        die(f"no rounds in {root}")
    cfg = config_for(root)

    explicit_label = getattr(args, "label", None)
    force_summary = bool(getattr(args, "summary", False))
    auto_summary = (explicit_label is None) and _is_climb_complete(rows, cfg.get("rounds", 4))
    is_summary = force_summary or auto_summary

    if is_summary:
        kept = args.kept or ("0" if "0" in rows else all_rows[0]["label"])
        target_label = explicit_label if (explicit_label and explicit_label != "final") else (last_kept(root) or kept)
        html_path = os.path.join(root, "review-summary.html")
        title_text = f"{cfg.get('screen')} — Full Climb Summary (Baseline {kept} vs Final {target_label})"
    else:
        target_label = explicit_label or all_rows[-1]["label"]
        if target_label not in rows:
            die(f"no round {target_label} in {root}")
        kept = args.kept or last_kept(root, exclude=target_label)
        html_path = os.path.join(root, f"review-{target_label}.html")
        title_text = f"{cfg.get('screen')} — round {target_label}"

    prev = rows.get(kept) if kept else None
    target_row = rows.get(target_label) or {}

    new_imgs = dict(_collect_images(os.path.join(root, "shots", target_label)))
    old_imgs = dict(_collect_images(os.path.join(root, "shots", kept))) if kept else {}
    pairs = sorted(set(new_imgs) | set(old_imgs))
    has_cmp = bool(kept)
    has_pillow = _has_pillow()

    parts = [f"<!doctype html><meta charset='utf-8'><title>{_esc(title_text)}</title><style>{CSS}</style>"]
    parts.append(f"<h1>{_esc(title_text)}</h1>")
    state = "summary" if is_summary else state_of(target_row)
    pill_cls = "kept" if is_summary else state
    parts.append(f"<div class='meta'>mode <span class='pill {_esc(pill_cls)}'>{_esc(state)}</span>")
    if kept:
        parts.append(f" · baseline/kept: <b>round {_esc(kept)}</b> vs candidate: <b>round {_esc(target_label)}</b>")
    warning = bias_warning(root)
    if warning:
        parts.append(f" · <span style='color:#ffb4b4'>{_esc(warning)}</span>")
    parts.append("</div>")

    base_score_doc = (rows.get("0") or {}).get("score") if is_summary else (prev.get("score") if prev else None)
    final_score_doc = (rows.get("final") or {}).get("score") if (is_summary and "final" in rows) else target_row.get("score")
    if base_score_doc and base_score_doc.get("scores") and final_score_doc and final_score_doc.get("scores"):
        right_hdr = "final score" if (is_summary and "final" in rows) else f"round {target_label}"
        left_hdr = "round 0 (baseline)" if is_summary else f"round {kept}"
        parts.append(f"<h2>Scores</h2><table><tr><th>criterion</th><th>{_esc(left_hdr)}</th><th>{_esc(right_hdr)}</th><th>change</th></tr>")
        for key in (final_score_doc.get("criteria") or cfg.get("criteria") or []) + ["overall"]:
            a = (base_score_doc.get("scores") or {}).get(key)
            b = (final_score_doc.get("scores") or {}).get(key)
            if a is None or b is None:
                continue
            d = b - a
            cls = "kept" if d > 0 else ("reverted" if d < 0 else "")
            mark = f"<span class='pill {cls}'>{'+' if d > 0 else ''}{d}</span>" if d else "0"
            parts.append(f"<tr><td>{_esc(key)}</td><td>{_esc(a)}</td><td>{_esc(b)}</td><td>{mark}</td></tr>")
        parts.append("</table>")

    show_timeline = is_summary or bool(getattr(args, "all_rounds", False))
    if show_timeline and len(all_rows) > 1:
        parts.append("<h2>Progression Timeline</h2>")
        parts.append("<table><tr><th>round</th><th>outcome</th><th>blind pick</th><th>skeptic</th><th>summary / reason</th></tr>")
        for r in all_rows:
            r_lbl = r["label"]
            r_state = state_of(r)
            r_comp = r.get("compare") or {}
            r_score = r.get("score") or {}
            pick_txt = r_comp.get("better_overall") or "-"
            if r_comp.get("mapping") and pick_txt in ("new", "kept"):
                m = r_comp["mapping"]
                folder = "A" if m.get("A") == pick_txt else "B"
                pick_txt = f"{pick_txt} (folder {folder})"
            sk = r_comp.get("skeptic")
            sk_txt = f"{sk.get('case')}: {len(sk.get('confirmed') or [])} confirmed, {len(sk.get('retracted') or [])} retracted" if sk else "-"
            reason = r_comp.get("why") or r_score.get("verdict") or "-"
            parts.append(
                f"<tr><td><b>{_esc(r_lbl)}</b></td>"
                f"<td><span class='pill {_esc(r_state)}'>{_esc(r_state)}</span></td>"
                f"<td>{_esc(pick_txt)}</td>"
                f"<td>{_esc(sk_txt)}</td>"
                f"<td>{_esc(reason)}</td></tr>"
            )
        parts.append("</table>")

    def img_src(fpath):
        if args.embed:
            with open(fpath, "rb") as fh:
                return "data:image/png;base64," + base64.b64encode(fh.read()).decode("ascii")
        return os.path.relpath(fpath, os.path.dirname(html_path)).replace(os.sep, "/")

    grid_cls = "grid cols3" if has_cmp else "grid"
    parts.append("<h2>Captures (Viewports &amp; Interactive States)</h2>")
    for rel in pairs:
        theme_name, kind_name = _format_capture_title(rel)
        parts.append(f"<h3><span class='badge-state'>{_esc(theme_name)}</span> &nbsp;{_esc(kind_name)} <span class='where'>({_esc(rel)})</span></h3>")
        parts.append(f"<div class='{grid_cls}'>")
        old_src = img_src(old_imgs[rel]) if rel in old_imgs else None
        new_src = img_src(new_imgs[rel]) if rel in new_imgs else None

        for lbl, src_val in ((f"round {kept}" if kept else "kept", old_src), (f"round {target_label}", new_src)):
            if src_val:
                parts.append(f"<figure><figcaption><span>{_esc(lbl)}</span><span>{_esc(kind_name)}</span></figcaption>"
                             f"<img class='lb-zoomable' src='{_esc(src_val)}' alt='{_esc(lbl)} {_esc(rel)}'></figure>")
            else:
                parts.append(f"<figure><figcaption><span>{_esc(lbl)}</span><span>{_esc(kind_name)}</span></figcaption>"
                             f"<div style='padding:40px;text-align:center;color:#8d96a5'>not captured</div></figure>")

        if has_cmp:
            if old_src and new_src:
                diff_src = None
                pct_badge = ""
                if has_pillow:
                    diff_tag = f"{kept}-vs-{target_label}" if is_summary else target_label
                    diff_out = os.path.join(root, ".diff_cache", diff_tag, rel.replace(os.sep, "_").replace("/", "_"))
                    ok, pct = _make_diff_heatmap(old_imgs[rel], new_imgs[rel], diff_out)
                    if ok:
                        diff_src = img_src(diff_out)
                        pct_badge = f"<span class='cmp-pct'>{pct}% changed</span>"

                diff_tab = "<button type='button' class='cmp-tab' data-mode='diff'>Diff</button>" if diff_src else ""
                parts.append("<figure class='cmp-card'><figcaption>"
                             "<span class='cmp-tabs'>"
                             "<button type='button' class='cmp-tab active' data-mode='slider'>Slider</button>"
                             "<button type='button' class='cmp-tab' data-mode='hold'>Hold</button>"
                             f"{diff_tab}</span>{pct_badge}</figcaption>")
                parts.append("<div class='cmp-pane active' data-mode='slider'>"
                             "<div class='cmp-slider-wrap' style='--pos:50%'>"
                             f"<img src='{_esc(new_src)}' alt='after {_esc(rel)}'>"
                             f"<img class='cmp-before' src='{_esc(old_src)}' alt='before {_esc(rel)}'>"
                             "<div class='cmp-divider'></div>"
                             f"<span class='cmp-tag left'>Before (r{_esc(kept)})</span>"
                             f"<span class='cmp-tag right'>After (r{_esc(target_label)})</span>"
                             "<input type='range' class='cmp-range' min='0' max='100' value='50' aria-label='Before/After slider'>"
                             "</div></div>")
                parts.append("<div class='cmp-pane' data-mode='hold'>"
                             "<div class='cmp-hold-wrap'>"
                             f"<img class='cmp-hold-after' src='{_esc(new_src)}' alt='after {_esc(rel)}'>"
                             f"<img class='cmp-hold-before' src='{_esc(old_src)}' alt='before {_esc(rel)}'>"
                             "<span class='cmp-hold-hint'>Press &amp; hold to view Before</span>"
                             "</div></div>")
                if diff_src:
                    parts.append("<div class='cmp-pane' data-mode='diff'>"
                                 f"<img class='lb-zoomable' src='{_esc(diff_src)}' alt='diff {_esc(rel)}'>"
                                 "<div class='diff-legend'>"
                                 "<span><span class='dot dot-old'></span>Old / moved from</span>"
                                 "<span><span class='dot dot-new'></span>New / moved to</span>"
                                 "</div></div>")
                parts.append("</figure>")
            else:
                parts.append("<figure><figcaption>compare</figcaption>"
                             "<div style='padding:40px;text-align:center;color:#8d96a5'>no pair</div></figure>")
        parts.append("</div>")

    score = final_score_doc or {}
    comp = target_row.get("compare") or {}
    if score.get("verdict") or comp.get("why"):
        parts.append("<h2>Reviewer Notes</h2>")
        if score.get("verdict"):
            parts.append(f"<div class='card'><b>Score verdict:</b> {_esc(score['verdict'])}</div>")
        if comp.get("why"):
            parts.append(f"<div class='card'><b>Blind pick ({_esc(comp.get('better_overall'))}):</b> {_esc(comp['why'])}</div>")

    findings = sorted(score.get("findings", []), key=lambda f: SEV_ORDER.get(f.get("severity"), 3))
    if findings:
        parts.append("<h2>Open Findings</h2>")
        for f in findings:
            sev = f.get("severity", "low")
            parts.append("<div class='card'>"
                         f"<span class='pill {_esc(sev)}'>{_esc(sev)}</span> <b>{_esc(f.get('criterion','?'))}</b><br>"
                         f"{_esc(f.get('defect',''))}"
                         f"<div class='where'>{_esc(f.get('evidence',''))}</div>"
                         f"<div class='where'>fix: {_esc(f.get('fix',''))}</div></div>")
    regs = comp.get("regressions", [])
    if regs:
        parts.append("<h2>Regressions</h2>")
        for r in regs:
            parts.append(f"<div class='card'><span class='pill high'>regression</span> "
                         f"worse in {_esc(r.get('worse_in'))}<div class='where'>{_esc(r.get('evidence'))}: {_esc(r.get('what'))}</div></div>")
    if score.get("strengths"):
        parts.append("<h2>Strengths to Keep</h2><div class='card'>" + "<br>".join(_esc(s) for s in score["strengths"]) + "</div>")

    parts.append(LIGHTBOX_JS)
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))
    print(f"wrote {html_path}")
    if args.open:
        import webbrowser
        webbrowser.open("file://" + os.path.abspath(html_path))
    elif not args.embed:
        print("open it in a browser (or re-run with --embed for a single shareable file)")


def cmd_status(args):
    root = args.run_dir
    cfg = config_for(root)
    states_cnt = len(cfg.get("states") or [])
    print(f"{cfg.get('screen')}  |  {', '.join(cfg.get('criteria', []))}  |  budget {cfg.get('rounds')}  |  states {states_cnt}")
    rounds = sorted(os.listdir(os.path.join(root, "rounds"))) if os.path.isdir(os.path.join(root, "rounds")) else []
    for label in rounds:
        parts = []
        v = load(os.path.join(rd(root, label), "verdict.json"))
        if v and v.get("complete") and "scores" in v:
            parts.append(f"overall {v['scores']['overall']}")
        elif v:
            parts.append(f"score pending ({v.get('reason')})")
        c = load(os.path.join(rd(root, label), "compare-verdict.json"))
        if c and c.get("complete"):
            parts.append(f"picked {c.get('better_overall')}")
        elif c:
            parts.append(f"compare pending ({c.get('reason')})")
        print(f"  {label:<6} {' | '.join(parts) or 'no verdict yet'}")
    pending_holds = _pending_holds(root)
    if pending_holds:
        print(f"cleanup: {len(pending_holds)} transient hold(s) still in the source - "
              f"`{nxt('hold', root, '--revert')}`")


def cmd_locate(args):
    root, label = args.run_dir, args.label
    base = os.path.join(root, "upload", label)
    if not os.path.isdir(base):
        base = os.path.join(root, "shots", label)
    if not os.path.isdir(base):
        die(f"no shots for {label}")
    for _, full in _collect_images(base):
        print(os.path.abspath(full))


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    p = argparse.ArgumentParser(prog="hillclimb")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("plan"); s.add_argument("run_dir"); s.add_argument("--screen"); s.add_argument("--criteria")
    s.add_argument("--url"); s.add_argument("--wait-selector"); s.add_argument("--viewports")
    s.add_argument("--rounds", type=int, default=4); s.add_argument("--themes"); s.add_argument("--full-page", action="store_true")
    s.add_argument("--locale", help="browser locale, e.g. en-US or ar-EG; recorded in manifest.json")
    s.add_argument("--pixel-poll-ms", type=int,
                   help=f"how often to sample the viewport while waiting for it to settle (default {DEFAULT_PIXEL_POLL_MS})")
    s.add_argument("--settle-ceiling-ms", type=int,
                   help=f"give up waiting for a page that never stops moving after this long (default {DEFAULT_SETTLE_CEILING_MS})")
    s.add_argument("--motion", choices=list(MOTION_MODES),
                   help="also record motion next to the stills: off (default), video, filmstrip, gif, apng")
    s.add_argument("--reviewer-mode", choices=["manual", "api", "subagent"],
                   help="who judges the images: manual paste, an automated vision API call, or an isolated subagent")
    s.add_argument("--subagent-model", help="model for the isolated subagent reviewer (e.g. pro, flash, inherit)")
    s.add_argument("--storage-state", help="Playwright storageState JSON (cookies + localStorage) for a page behind a login")
    s.add_argument("--src", help="source folder the timed-navigation detection indexes (default: src, app, pages)")
    s.add_argument("--settle-ms", type=int, help="milliseconds to wait for the page to settle before a shot (default: 900)")
    s.add_argument("--scroll", type=int, help="extra viewport slices to capture down the page (0 = top viewport only)")
    s.set_defaults(fn=cmd_plan)

    s = sub.add_parser("discover"); s.add_argument("run_dir")
    s.add_argument("--url"); s.add_argument("--wait-selector")
    s.add_argument("--viewport", default="desktop", help="viewport to inspect: desktop, tablet, or mobile")
    s.add_argument("--limit", type=int, default=25, help="max elements to print to stdout (0 = all; full list always saved)")
    s.add_argument("--dom-file", help="parse an existing DOM JSON snapshot instead of launching Playwright")
    s.set_defaults(fn=cmd_discover)

    s = sub.add_parser("state"); s.add_argument("run_dir")
    s.add_argument("action", choices=["list", "add", "remove", "clear"])
    s.add_argument("name", nargs="?")
    s.add_argument("--pick", type=int, help="1-based index from `hc discover`")
    s.add_argument("--testid", help="data-testid / data-test / data-cy attribute")
    s.add_argument("--selector", help="CSS selector for the trigger element")
    s.add_argument("--text", help="accessible name / aria-label / visible text")
    s.add_argument("--viewports", help="optional comma-separated viewports where this state applies (e.g. mobile)")
    s.add_argument("--reset", default="escape", help="how to close state: escape | click_again | click:<css> | reload | none")
    s.add_argument("--pre-tap", action="append", metavar="TARGET",
                   help="click a prerequisite control before the trigger (repeatable; for nested menus/dialogs); "
                        "TARGET is text=Label, testid=id, css=<selector>, or a bare CSS selector")
    s.add_argument("--fill", action="append", metavar="TARGET=TEXT",
                   help="type into a field before the trigger (repeatable); TARGET=TEXT, split on the last '=' "
                        "(e.g. --fill \"css=#search=hello\")")
    s.add_argument("--wait-ms", type=int, default=500, help="animation settle delay in ms (default: 500)")
    s.set_defaults(fn=cmd_state)

    s = sub.add_parser("shots"); s.add_argument("run_dir"); s.add_argument("label")
    s.add_argument("--pixel-poll-ms", type=int,
                   help=f"how often to sample the viewport while waiting for it to settle (default {DEFAULT_PIXEL_POLL_MS})")
    s.add_argument("--settle-ceiling-ms", type=int,
                   help=f"give up waiting for a page that never stops moving after this long (default {DEFAULT_SETTLE_CEILING_MS})")
    s.add_argument("--motion", choices=list(MOTION_MODES),
                   help="also record motion next to the stills: off (default), video, filmstrip, gif, apng")
    s.add_argument("--url"); s.add_argument("--wait-selector"); s.add_argument("--viewports")
    s.add_argument("--full-page", action="store_true")
    s.add_argument("--themes", help="comma-separated: light, dark, or light,dark")
    s.add_argument("--locale", help="browser locale, e.g. en-US; overrides config")
    s.add_argument("--src", help="source folder the timed-navigation detection indexes")
    s.add_argument("--settle-ms", type=int, help="milliseconds to wait for the page to settle before a shot")
    s.add_argument("--scroll", type=int, help="extra viewport slices to capture down the page")
    s.add_argument("--allow-transient", action="store_true",
                   help="keep the capture even when the page navigates away on its own")
    s.add_argument("--no-auto-hold", action="store_true",
                   help="stop at the first self-navigation and print the steps instead of holding it")
    s.add_argument("--no-hold-check", action="store_true", help="skip the second-frame confirmation")
    s.add_argument("--storage-state", help="Playwright storageState JSON (cookies + localStorage) for a page behind a login")
    s.add_argument("--no-server-wait", action="store_true", help="do not wait for the dev server to answer before capturing")
    s.add_argument("--load-timeout", type=int, metavar="MS",
                   help="ceiling for network idle + a stable DOM (default 20000)")
    s.add_argument("--dom-quiet-ms", type=int, metavar="MS",
                   help="how long the DOM has to stay quiet before it counts as settled (default 500)")
    s.set_defaults(fn=cmd_shots)

    s = sub.add_parser("size"); s.add_argument("image"); s.add_argument("max_side", nargs="?", type=int, default=1100)
    s.set_defaults(fn=cmd_size)

    s = sub.add_parser("brief"); s.add_argument("run_dir"); s.add_argument("label")
    s.add_argument("--compare"); s.add_argument("--no-clip", action="store_true")
    s.add_argument("--strict-delta", action="store_true", help="upload changed captures only without base viewport context")
    s.add_argument("--all-states", action="store_true", help="upload all captures even if unchanged from kept round")
    s.set_defaults(fn=cmd_brief)

    s = sub.add_parser("save"); s.add_argument("run_dir"); s.add_argument("label"); s.add_argument("reply", nargs="?")
    s.add_argument("--compare"); s.add_argument("--clip", action="store_true")
    s.set_defaults(fn=cmd_save)

    s = sub.add_parser("diff"); s.add_argument("run_dir"); s.add_argument("kept"); s.add_argument("new")
    s.add_argument("--fast", action="store_true")
    s.set_defaults(fn=cmd_diff)

    s = sub.add_parser("start"); s.add_argument("run_dir"); s.add_argument("--screen"); s.add_argument("--criteria")
    s.add_argument("--url"); s.add_argument("--wait-selector"); s.add_argument("--viewports")
    s.add_argument("--rounds", type=int, default=4); s.add_argument("--label"); s.add_argument("--themes")
    s.add_argument("--full-page", action="store_true", help="capture full document instead of viewport")
    s.add_argument("--manual", action="store_true", help="skip Playwright; use images already in shots/<label>/")
    s.add_argument("--locale", help="browser locale, e.g. en-US; recorded in manifest.json")
    s.add_argument("--fast", action="store_true", help="blind A/B compare only (rounds >= 1 are compare-only)")
    s.add_argument("--kept", help="kept round to compare against")
    s.add_argument("--strict-delta", action="store_true", help="upload changed captures only without base viewport context")
    s.add_argument("--all-states", action="store_true", help="upload all captures even if unchanged")
    s.add_argument("--no-clip", action="store_true", help="do not copy prompt to clipboard")
    s.add_argument("--pixel-poll-ms", type=int,
                   help=f"how often to sample the viewport while waiting for it to settle (default {DEFAULT_PIXEL_POLL_MS})")
    s.add_argument("--settle-ceiling-ms", type=int,
                   help=f"give up waiting for a page that never stops moving after this long (default {DEFAULT_SETTLE_CEILING_MS})")
    s.add_argument("--motion", choices=list(MOTION_MODES),
                   help="also record motion next to the stills: off (default), video, filmstrip, gif, apng")
    s.add_argument("--reviewer-mode", choices=["manual", "api", "subagent"],
                   help="who judges the images: manual paste, an automated vision API call, or an isolated subagent")
    s.add_argument("--subagent-model", help="override the isolated subagent reviewer model (e.g. pro, flash)")
    s.add_argument("--storage-state", help="Playwright storageState JSON (cookies + localStorage) for a page behind a login")
    s.add_argument("--no-server-wait", action="store_true", help="do not wait for the dev server to answer before capturing")
    s.add_argument("--load-timeout", type=int, metavar="MS",
                   help="ceiling for network idle + a stable DOM (default 20000); the wait ends as soon as both hold")
    s.add_argument("--dom-quiet-ms", type=int, metavar="MS",
                   help="how long the DOM has to stay quiet before it counts as settled (default 500)")
    s.add_argument("--lint-path", help="path the free web design lint scans (default: src)")
    s.add_argument("--strict", action="store_true", help="abort before capture while lint finds a suspect")
    s.add_argument("--api", choices=["gemini", "openai", "openrouter"], help="optional automated vision API call")
    s.add_argument("--api-model"); s.add_argument("--api-url")
    s.add_argument("--src", help="source folder the timed-navigation detection indexes (default: src)")
    s.add_argument("--settle-ms", type=int, help="milliseconds to wait for the page to settle before a shot")
    s.add_argument("--scroll", type=int, help="extra viewport slices to capture down the page")
    s.add_argument("--allow-transient", action="store_true",
                   help="keep the capture even when the page navigates away on its own")
    s.add_argument("--no-auto-hold", action="store_true",
                   help="stop at the first self-navigation and print the steps instead of holding it")
    s.add_argument("--no-hold-check", action="store_true", help="skip the second-frame confirmation")
    s.set_defaults(fn=cmd_start)

    s = sub.add_parser("finish"); s.add_argument("run_dir"); s.add_argument("label"); s.add_argument("reply", nargs="?")
    s.add_argument("--clip", action="store_true", help="read reviewer reply directly from clipboard")
    s.add_argument("--compare", nargs="?", const="__CLIP__", metavar="REPLY",
                   help="blind-comparison reply file (or omit filename when using --clip)")
    s.add_argument("--skeptic", metavar="REPLY", help="skeptic follow-up reply for a contested round")
    s.add_argument("--kept")
    s.add_argument("--fast", action="store_true")
    s.add_argument("--no-clip", action="store_true")
    s.add_argument("--api", choices=["gemini", "openai", "openrouter"])
    s.add_argument("--api-model"); s.add_argument("--api-url")
    s.set_defaults(fn=cmd_finish)

    s = sub.add_parser("settle"); s.add_argument("run_dir"); s.add_argument("decision", nargs="?")
    s.add_argument("--list", action="store_true"); s.add_argument("--clear", action="store_true")
    s.set_defaults(fn=cmd_settle)

    s = sub.add_parser("preflight"); s.add_argument("target", help="web source file or directory to inspect")
    s.add_argument("--strict", action="store_true", help="exit 1 if any warning is found")
    s.set_defaults(fn=cmd_preflight)

    s = sub.add_parser("lint"); s.add_argument("run_dir")
    s.add_argument("--path", help="web source file or directory to scan (default: src)")
    s.add_argument("--strict", action="store_true", help="exit 1 if any suspect is found")
    s.set_defaults(fn=cmd_lint)

    s = sub.add_parser("hold"); s.add_argument("run_dir")
    s.add_argument("--revert", action="store_true", help="put the files back the way the run found them")
    s.set_defaults(fn=cmd_hold)

    s = sub.add_parser("next"); s.add_argument("run_dir"); s.set_defaults(fn=cmd_next)
    s = sub.add_parser("logs"); s.add_argument("run_dir"); s.add_argument("--round"); s.set_defaults(fn=cmd_logs)
    s = sub.add_parser("compare-html"); s.add_argument("run_dir"); s.add_argument("label", nargs="?")
    s.add_argument("--kept"); s.add_argument("--summary", action="store_true", help="compare baseline 0 vs last kept + full timeline")
    s.add_argument("--all-rounds", action="store_true", help="include full progression timeline table")
    s.add_argument("--embed", action="store_true"); s.add_argument("--open", action="store_true")
    s.set_defaults(fn=cmd_compare_html)
    s = sub.add_parser("status"); s.add_argument("run_dir"); s.set_defaults(fn=cmd_status)
    s = sub.add_parser("locate"); s.add_argument("run_dir"); s.add_argument("label"); s.set_defaults(fn=cmd_locate)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
