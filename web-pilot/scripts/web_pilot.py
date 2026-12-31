#!/usr/bin/env python3
"""wp - drive a running web app from the shell at the lowest token cost.

The transport is Playwright (scripts/wp_bridge.mjs). This wrapper adds what an
agent needs to spend few tokens: stable refs instead of selectors, one line
per control, and a delta instead of the whole screen after every action.

  wp use http://localhost:3000      remember the app
  wp snap                           the page, numbered
  wp click #3                       act on a ref, get only what changed

Exit codes: 0 ok, 1 page or connection failure, 2 usage or bad ref, 3 a
question the agent has to ask before it can go on.
"""
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

VERSION = "0.1.0"
MAX_TEXT = 60
MAX_ERROR = 220
MAX_FIND = 20
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
BRIDGE = os.path.join(HERE, "wp_bridge.mjs")
DEFAULT_TIMEOUT = int(os.environ.get("WP_TIMEOUT", "30"))

GLOBAL = ("timeout", "settle", "cdp", "headed", "viewport", "locale", "project")


class Fail(Exception):
    def __init__(self, msg, code=1):
        Exception.__init__(self, msg)
        self.msg = msg
        self.code = code


def die(msg, code=2):
    raise Fail(msg, code)


# ---------------------------------------------------------------- state file

def home():
    return os.path.expanduser("~")


def state_path():
    p = os.environ.get("WP_STATE")
    if p:
        return os.path.abspath(os.path.expanduser(p))
    return os.path.join(home(), ".web-pilot", "state.json")


def load_state():
    try:
        with open(state_path(), encoding="utf-8") as f:
            st = json.load(f)
        if isinstance(st, dict):
            st.setdefault("targets", {})
            st.setdefault("record", None)
            return st
    except (OSError, ValueError):
        pass
    return {"target": None, "targets": {}, "record": None}


def save_state(st):
    p = state_path()
    try:
        d = os.path.dirname(p)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)
    except OSError as e:
        die("cannot write state file %s: %s" % (p, e))


def session(st, key, create=False):
    if create:
        return st["targets"].setdefault(
            key, {"seq": 0, "els": [], "ts": int(time.time()), "last": "", "path": "",
                  "dev": "", "mode": "headless", "cdp": "", "viewport": ""})
    return st["targets"].get(key) or {"seq": 0, "els": [], "ts": 0, "last": "",
                                      "path": "", "dev": "", "mode": "headless",
                                      "cdp": "", "viewport": ""}


# --------------------------------------------------------------------- args

class Args:
    """Tiny flag parser: the flags an agent types stay a single short line."""

    def __init__(self, argv, valued=(), boolean=(), multi=()):
        self.pos = []
        self.val = {}
        self.flag = set()
        self.multi = {}
        valued = tuple(valued) + GLOBAL
        i = 0
        while i < len(argv):
            a = argv[i]
            if a == "--":
                self.pos.extend(argv[i + 1:])
                break
            if a.startswith("-") and a != "-":
                name = a.lstrip("-")
                inline = None
                if "=" in name:
                    name, inline = name.split("=", 1)
                if name in valued:
                    if inline is None:
                        i += 1
                        if i >= len(argv):
                            die("--%s needs a value" % name)
                        inline = argv[i]
                    self.val[name] = inline
                elif name in multi:
                    if inline is None:
                        i += 1
                        if i >= len(argv):
                            die("--%s needs a value" % name)
                        inline = argv[i]
                    self.multi.setdefault(name, []).append(inline)
                elif name in boolean:
                    self.flag.add(name)
                else:
                    die("unknown flag --%s" % name)
            else:
                self.pos.append(a)
            i += 1

    def get(self, name, default=None):
        return self.val.get(name, default)

    def has(self, name):
        return name in self.flag

    def many(self, name):
        return self.multi.get(name, [])


def timeout_of(args):
    raw = args.get("timeout")
    if raw is None:
        return DEFAULT_TIMEOUT
    try:
        return max(1, int(raw))
    except ValueError:
        die("--timeout wants seconds, got %r" % raw)


# ------------------------------------------------------------------- bridge

def bridge_cmd():
    raw = os.environ.get("WP_BRIDGE")
    if raw:
        return shlex.split(raw)
    node = os.environ.get("WP_NODE", "node")
    return [node, BRIDGE]


def daemon_file():
    return os.path.join(os.path.dirname(state_path()), "browser.json")


def read_daemon():
    try:
        with open(daemon_file(), encoding="utf-8") as f:
            doc = json.load(f)
        return int(doc.get("port") or 0), int(doc.get("pid") or 0)
    except (OSError, ValueError, TypeError):
        return 0, 0


def bridge_stamp():
    """The bridge file's identity: a daemon started from an older copy must not serve."""
    try:
        st = os.stat(BRIDGE)
        return "%d.%d" % (int(st.st_mtime), st.st_size)
    except OSError:
        return ""


def write_daemon(port, pid):
    p = daemon_file()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"port": port, "pid": pid, "bridge": bridge_stamp()}, f)


def http_json(url, payload=None, timeout=5):
    """One tiny HTTP call to the browser daemon. Stdlib only, no requests."""
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def ping(port):
    if not port:
        return False
    try:
        doc = http_json("http://127.0.0.1:%d/ping" % port, timeout=2)
        return bool(doc.get("ok"))
    except (urllib.error.URLError, OSError, ValueError):
        return False


def start_daemon():
    cmd = bridge_cmd() + ["--serve"]
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             start_new_session=True)
    except FileNotFoundError:
        die("bridge not found: %s (Node 18+ is required)" % cmd[0], 1)
    line = p.stdout.readline().decode("utf-8", "replace").strip()
    if not line:
        err = p.stderr.read().decode("utf-8", "replace")
        if "Cannot find package 'playwright'" in err or "ERR_MODULE_NOT_FOUND" in err:
            die("Playwright is not installed here. Run "
                "`npm install -D playwright && npx playwright install chromium`.")
        die((err.strip().splitlines() or ["the browser daemon did not start"])[-1][:MAX_ERROR])
    try:
        doc = json.loads(line)
    except ValueError:
        die("the browser daemon said %r" % line[:MAX_ERROR])
    write_daemon(doc["port"], doc.get("pid") or p.pid)
    return int(doc["port"])


def ensure_daemon():
    port, _ = read_daemon()
    if ping(port):
        if daemon_stamp_matches():
            return port
        # The bridge changed under a running daemon, so every call answers with the
        # old code's error and nothing in the output says why. Restart it instead.
        stop_daemon()
    return start_daemon()


def daemon_stamp_matches():
    try:
        with open(daemon_file(), encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return True
    stored = doc.get("bridge")
    return not stored or stored == bridge_stamp()


def stop_daemon():
    port, pid = read_daemon()
    stopped = False
    if ping(port):
        try:
            http_json("http://127.0.0.1:%d/stop" % port, timeout=3)
            stopped = True
        except (urllib.error.URLError, OSError, ValueError):
            pass
    if pid:
        try:
            os.kill(pid, signal.SIGTERM)
            stopped = True
        except OSError:
            pass
    try:
        os.remove(daemon_file())
    except OSError:
        pass
    return stopped


def bridge(req, timeout=None):
    """One browser command: JSON over HTTP to the daemon. The daemon keeps
    the page open between commands, so a dialog stays open too."""
    limit = timeout or int(req.get("timeout") or DEFAULT_TIMEOUT)
    for attempt in (1, 2):
        port = ensure_daemon()
        try:
            doc = http_json("http://127.0.0.1:%d/cmd" % port, req, timeout=limit + 20)
            break
        except (urllib.error.URLError, OSError, ValueError) as e:
            if attempt == 2:
                die("the browser stopped answering (%s)" % str(e)[:120], 1)
            stop_daemon()
            continue
    if not doc.get("ok"):
        msg = str(doc.get("error") or "the browser command failed")
        low = msg.lower()
        if "timeout" in low or "exceeded" in low:
            die("timed out: %s" % msg[:MAX_ERROR], 1)
        if "no element matches" in low or "strict mode" in low:
            die("nothing matched that selector: %s" % msg[:MAX_ERROR], 1)
        die(msg[:MAX_ERROR], 1)
    return doc


# ------------------------------------------------------- rows, refs, format

def clean(text, limit=MAX_TEXT):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    if limit and len(t) > limit:
        t = t[:limit - 1] + "\u2026"
    return t


def sig_of(el):
    """What makes this element the same element on the next read."""
    if el.get("testid"):
        return "t:" + el["testid"]
    if el.get("id"):
        return "i:" + el["id"]
    return "|".join([el.get("kind") or "control", el.get("role") or "",
                     el.get("type") or "", el.get("name") or ""])


def state_sig(row):
    """What makes a row print as `~` when it changes."""
    return "|".join([row.get("name") or "", row.get("value") or "",
                     "1" if row.get("disabled") else "0",
                     str(row.get("checked")), str(row.get("expanded")),
                     "1" if row.get("in_view") else "0"])


def fmt(row, want_bounds=False):
    head = "#%d " % row["ref"]
    if row.get("kind") == "text":
        tag = row.get("tag") or "text"
        line = head + tag
    else:
        line = head + (row.get("role") or "control")
        if row.get("type") and row.get("type") not in ("", "text"):
            line += " type=" + row["type"]
    if row.get("name"):
        line += ' "%s"' % clean(row["name"])
    if row.get("testid"):
        line += " testid=" + clean(row["testid"], 40)
    elif row.get("id"):
        line += " id=" + clean(row["id"], 40)
    if row.get("value"):
        line += ' value="%s"' % clean(row["value"], 40)
    if row.get("checked"):
        line += " on"
    if row.get("expanded") == "true":
        line += " exp"
    if row.get("disabled"):
        line += " off"
    if not row.get("in_view", True):
        line += " out"
    if want_bounds:
        line += " @%d,%d,%dx%d" % (row["x"], row["y"], row["w"], row["h"])
    return line


def print_rows(rows, header=None, want_bounds=False, out=None):
    out = out or sys.stdout
    if header:
        out.write(header + "\n")
    for r in rows:
        out.write(fmt(r, want_bounds) + "\n")


def build_rows(prev, elements, known=None, seq=0):
    """Number the elements: a known signature keeps its ref, new ones go on.

    The map outlives one snapshot, so an element that comes back after a
    navigation keeps the number it had, and no number is ever reused.
    """
    known = dict(known or {})
    for r in prev:
        known.setdefault(r["sig"], r["ref"])
    top = max([seq] + [r["ref"] for r in prev] + list(known.values()) + [0])
    rows = []
    for el in elements:
        s = sig_of(el)
        if s in known:
            ref = known[s]
        else:
            top += 1
            ref = top
            known[s] = ref
        row = dict(el)
        row["ref"] = ref
        row["sig"] = s
        rows.append(row)
    return rows


def apply_snapshot(st, key, doc):
    s = session(st, key, create=True)
    prev = s.get("els") or []
    rows = build_rows(prev, doc.get("elements") or [],
                      s.get("map") or {}, s.get("seq") or 0)
    s["els"] = rows
    merged = dict(s.get("map") or {})
    merged.update({r["sig"]: r["ref"] for r in rows})
    s["map"] = merged
    s["seq"] = max([r["ref"] for r in rows] + [s.get("seq") or 0])
    s["ts"] = int(time.time())
    path = path_of(doc.get("url") or "")
    s["path"] = path
    return rows, path


def path_of(url):
    m = re.match(r"^[a-z]+://[^/]+(/.*)?$", url or "")
    if not m:
        return url or ""
    p = m.group(1) or "/"
    return p if len(p) <= 60 else p[:59] + "\u2026"


def snap_header(rows, doc, path, prev_path):
    head = "snap %d/%d" % (len(rows), len(doc.get("elements") or []))
    if path and path != prev_path:
        head += " @" + path
    return head


# -------------------------------------------------------------------- delta

def diff_against(baseline, rows):
    old = {r["sig"]: r for r in baseline}
    new = {r["sig"]: r for r in rows}
    minus = [old[s] for s in old if s not in new]
    plus = [new[s] for s in new if s not in old]
    tilde = []
    for s, r in new.items():
        if s in old and state_sig(old[s]) != state_sig(r):
            tilde.append((old[s], r))
    return plus, minus, tilde


def print_delta(rows, plus, minus, tilde, want_bounds=False, out=None):
    out = out or sys.stdout
    if not plus and not minus and not tilde:
        out.write("=\n")
        return
    for r in minus:
        out.write("- " + fmt(r, want_bounds) + "\n")
    for r in plus:
        out.write("+ " + fmt(r, want_bounds) + "\n")
    for was, now in tilde:
        line = fmt(now, want_bounds)
        if was.get("name") == now.get("name"):
            line = re.sub(r' "[^"]*"', "", line, count=1)
        out.write("~ " + line + "\n")


def changed_mostly(before, after):
    if not before:
        return True
    old = {r["sig"] for r in before}
    new = {r["sig"] for r in after}
    if not new:
        return True
    kept = len(old & new)
    return kept * 2 < len(new)


# ---------------------------------------------------------------- selectors

def selector_for(row, rows, allow_coords=True):
    """The strongest selector this row has: testid, id, role+name, text, point."""
    if row.get("testid"):
        return {"testid": row["testid"]}
    if row.get("id"):
        return {"id": row["id"]}
    name = clean(row.get("name"), 0)
    if name and row.get("role"):
        same = [r for r in rows if clean(r.get("name"), 0) == name
                and r.get("role") == row.get("role")]
        if len(same) == 1:
            return {"role": row["role"], "name": name}
    if name:
        same = [r for r in rows if clean(r.get("name"), 0) == name]
        if len(same) == 1:
            return {"text": name}
    if allow_coords and row.get("w") and row.get("h"):
        return {"x": row["x"] + row["w"] // 2, "y": row["y"] + row["h"] // 2}
    return None


def selector_label(sel):
    if not sel:
        return "?"
    if "testid" in sel:
        return "testid=" + sel["testid"]
    if "id" in sel:
        return "id=" + sel["id"]
    if "role" in sel:
        return "role=%s name=%r" % (sel["role"], sel.get("name", ""))
    if "text" in sel:
        return "text=%r" % sel["text"]
    if "label" in sel:
        return "label=%r" % sel["label"]
    if "placeholder" in sel:
        return "placeholder=%r" % sel["placeholder"]
    return "%d,%d" % (sel.get("x", 0), sel.get("y", 0))


def row_by_ref(rows, ref):
    for r in rows:
        if r.get("ref") == ref:
            return r
    return None


def parse_ref(token, rows):
    m = re.match(r"^#?(\d+)$", str(token or ""))
    if not m:
        die("not a ref: %r (a ref looks like #3)" % token)
    ref = int(m.group(1))
    row = row_by_ref(rows, ref)
    if not row:
        die("no ref #%d (last snap had %d refs)" % (ref, len(rows)))
    return row


def explicit_selector(args, rows):
    if args.get("testid"):
        return {"testid": args.get("testid")}
    if args.get("id"):
        return {"id": args.get("id")}
    if args.get("label"):
        return {"label": args.get("label")}
    if args.get("placeholder"):
        return {"placeholder": args.get("placeholder")}
    if args.get("role"):
        sel = {"role": args.get("role")}
        if args.get("name"):
            sel["name"] = args.get("name")
        return sel
    if args.get("text"):
        return {"text": args.get("text")}
    if args.get("x") is not None and args.get("y") is not None:
        try:
            return {"x": int(args.get("x")), "y": int(args.get("y"))}
        except ValueError:
            die("--x and --y want whole numbers")
    return None


# ------------------------------------------------------------------ target

def target_of(st, args=None):
    url = st.get("target")
    if not url:
        die("no app selected (wp use <url>)")
    return url


def profile_dir():
    return os.path.join(os.path.dirname(state_path()), "profile")


def request(st, args, cmd, **extra):
    url = target_of(st, args)
    s = session(st, url)
    req = {
        "cmd": cmd,
        "url": url,
        "timeout": timeout_of(args) if args else DEFAULT_TIMEOUT,
        "mode": s.get("mode") or "headless",
        "profile": profile_dir(),
        "project": (args.get("project") if args else None) or os.getcwd(),
    }
    if s.get("cdp"):
        req["cdp"] = s["cdp"]
    if s.get("viewport"):
        req["viewport"] = parse_viewport(s["viewport"])
    if args:
        if args.get("settle"):
            try:
                req["settle"] = int(args.get("settle"))
            except ValueError:
                die("--settle wants milliseconds")
        if args.has("headed"):
            req["mode"] = "headed"
        if args.get("cdp"):
            req["cdp"] = args.get("cdp")
            req["mode"] = "cdp"
        if args.get("viewport"):
            req["viewport"] = parse_viewport(args.get("viewport"))
            s["viewport"] = args.get("viewport")
        if args.get("locale"):
            req["locale"] = args.get("locale")
    req.update(extra)
    return req


def parse_viewport(raw):
    m = re.match(r"^(\d+)x(\d+)$", str(raw or ""))
    if not m:
        die("--viewport wants WxH, e.g. 1280x800")
    return {"width": int(m.group(1)), "height": int(m.group(2))}


# ------------------------------------------------------------------ actions

def words_of(rows, limit=3):
    out = []
    for r in rows:
        name = clean(r.get("name"), 40)
        if name and name not in out:
            out.append(name)
        if len(out) >= limit:
            break
    return out


def record_step(st, action, selector, extra=None, rows=None, before=None):
    rec = st.get("record")
    if not rec:
        return
    step = {"action": action, "selector": selector}
    if extra:
        step.update(extra)
    skip = step.pop("skip", None)
    if action == "open":
        expect = []
    else:
        plus, minus, tilde = diff_against(before or [], rows or [])
        changed = [r for r in plus] + [now for _, now in tilde]
        if skip:
            changed = [r for r in changed if clean(r.get("name"), 0) != skip]
        expect = words_of(changed, limit=2)
    if expect:
        step["expect"] = expect
    rec.setdefault("steps", []).append(step)


def act(st, args, key, req, ok_name, step=None, record=True):
    """One action: call the bridge, print the delta, record it if recording."""
    url = target_of(st, args)
    s = session(st, url)
    before = list(s.get("els") or [])
    doc = bridge(req)
    rows, path = apply_snapshot(st, url, doc)
    verbose = args.has("verbose")
    label = ok_name if verbose else ok_name
    sys.stdout.write("ok %s\n" % label)
    want_bounds = args.has("bounds")
    if changed_mostly(before, rows) and before:
        sys.stdout.write("full %d\n" % len(rows))
        print_rows(rows, want_bounds=want_bounds)
    else:
        plus, minus, tilde = diff_against(before, rows)
        print_delta(rows, plus, minus, tilde, want_bounds=want_bounds)
    if record and step:
        record_step(st, step["action"], step.get("selector"),
                    {k: v for k, v in step.items()
                     if k not in ("action", "selector")}, rows, before)
    s["last"] = ok_name
    save_state(st)
    return rows


def cmd_snap(st, args):
    url = target_of(st, args)
    s = session(st, url)
    prev_path = s.get("path") or ""
    req = request(st, args, "snap")
    doc = bridge(req)
    rows, path = apply_snapshot(st, url, doc)
    if args.has("raw"):
        sys.stdout.write(json.dumps(doc.get("elements") or [], ensure_ascii=False) + "\n")
        save_state(st)
        return
    head = snap_header(rows, doc, path, prev_path)
    print_rows(rows, header=head, want_bounds=args.has("bounds"))
    s["last"] = "snap"
    save_state(st)


def cmd_click(st, args):
    url = target_of(st, args)
    s = session(st, url)
    rows = s.get("els") or []
    if args.pos:
        row = parse_ref(args.pos[0], rows)
        sel = selector_for(row, rows)
        if not sel:
            die("no selector for #%d: pass --text or --testid" % row["ref"])
        label = "#%d %s" % (row["ref"], selector_label(sel))
    else:
        sel = explicit_selector(args, rows)
        if not sel:
            die("click needs a ref (#3) or --testid/--id/--role/--text/--x --y")
        label = selector_label(sel)
    req = request(st, args, "click", selector=sel)
    act(st, args, "click", req, label,
        {"action": "click", "selector": sel, "skip": row.get("name") if args.pos else None})


def is_field(row):
    if row.get("kind") == "text":
        return False
    if row.get("tag") in ("input", "textarea", "select"):
        return True
    return row.get("role") in ("textbox", "combobox", "searchbox")


def cmd_type(st, args):
    url = target_of(st, args)
    s = session(st, url)
    rows = s.get("els") or []
    text = None
    if len(args.pos) >= 2:
        row = parse_ref(args.pos[0], rows)
        text = args.pos[1]
        if not is_field(row):
            die("#%d is a %s, not a field: pass the ref of an input, textarea "
                "or editable" % (row["ref"], row.get("tag") or row.get("role")))
        sel = selector_for(row, rows)
        if not sel:
            die("no selector for #%d: pass --label or --placeholder" % row["ref"])
        label = "#%d %s" % (row["ref"], selector_label(sel))
    elif len(args.pos) == 1 and explicit_selector(args, rows):
        sel = explicit_selector(args, rows)
        text = args.pos[0]
        label = selector_label(sel)
    else:
        die('type needs a ref and the text: wp type #4 "a@b.io"')
    req = request(st, args, "type", selector=sel, text=text,
                  submit=bool(args.has("submit")))
    step = {"action": "type", "selector": sel, "text": text,
            "skip": row.get("name")}
    if args.has("submit"):
        step["submit"] = True
    act(st, args, "type", req, label + (" +enter" if args.has("submit") else ""), step)


def cmd_key(st, args):
    if not args.pos:
        die("key needs a name: enter, tab, escape, arrowdown, a-z")
    key = args.pos[0]
    mods = []
    if args.get("modifiers"):
        mods = [m.strip() for m in args.get("modifiers").split(",") if m.strip()]
    req = request(st, args, "key", key=key, modifiers=mods)
    act(st, args, "key", req, "key " + "+".join(mods + [key]),
        {"action": "key", "key": key, "modifiers": mods})


def cmd_scroll(st, args):
    url = target_of(st, args)
    s = session(st, url)
    rows = s.get("els") or []
    by = 500
    sel = None
    label = "scroll"
    if args.pos and re.match(r"^#?\d+$", args.pos[0]):
        row = parse_ref(args.pos[0], rows)
        sel = selector_for(row, rows, allow_coords=False)
        label = "#%d into view" % row["ref"]
        if not sel:
            die("no selector for #%d" % row["ref"])
    elif args.pos:
        word = args.pos[0].lower()
        if word in ("down", "up"):
            by = int(args.pos[1]) if len(args.pos) > 1 else 500
            by = by if word == "down" else -by
            label = "scroll %s %d" % (word, abs(by))
        elif re.match(r"^-?\d+$", word):
            by = int(word)
            label = "scroll %d" % by
        else:
            die("scroll wants down/up, pixels, or a ref")
    if args.get("by"):
        by = int(args.get("by"))
    req = request(st, args, "scroll", by=by, selector=sel)
    act(st, args, "scroll", req, label,
        {"action": "scroll", "by": by, "selector": sel})


def cmd_open(st, args):
    if not args.pos:
        die("open needs a url or a path")
    to = args.pos[0]
    url = target_of(st, args)
    if to.startswith("/"):
        root = re.match(r"^([a-z]+://[^/]+)", url)
        to = (root.group(1) if root else url.rstrip("/")) + to
    req = request(st, args, "open", to=to)
    act(st, args, "open", req, "open " + path_of(to),
        {"action": "open", "to": to})


def cmd_wait(st, args):
    if not args.pos:
        die("wait needs the words or text to wait for")
    words = " ".join(args.pos)
    req = request(st, args, "wait", text=words)
    act(st, args, "wait", req, 'wait "%s"' % clean(words, 40))


def cmd_shot(st, args):
    path = args.pos[0] if args.pos else os.path.join(".web-pilot", "shot.png")
    req = request(st, args, "shot", path=os.path.abspath(path), full=args.has("full"))
    doc = bridge(req)
    full = doc.get("full") or doc.get("height")
    sys.stdout.write("shot %s %sx%s\n" % (path, doc.get("width"), doc.get("height")))
    if args.has("full") and full:
        sys.stdout.write("full %s\n" % full)


def cmd_find(st, args):
    if not args.pos:
        die("find needs the words to look for")
    words = " ".join(args.pos).lower()
    url = target_of(st, args)
    s = session(st, url)
    rows = s.get("els") or []
    hits = [r for r in rows if words in fmt(r).lower()]
    if not hits:
        sys.stdout.write("none\n")
        return
    for r in hits[:MAX_FIND]:
        sys.stdout.write(fmt(r) + "\n")
    if len(hits) > MAX_FIND:
        sys.stdout.write("... %d more\n" % (len(hits) - MAX_FIND))


def cmd_stop(st, args):
    if stop_daemon():
        sys.stdout.write("browser stopped\n")
    else:
        sys.stdout.write("no browser was running\n")


def cmd_state(st, args):
    url = st.get("target")
    if not url:
        sys.stdout.write("tgt=none\n")
        return
    s = session(st, url)
    age = int(time.time()) - int(s.get("ts") or 0)
    port, _ = read_daemon()
    if ping(port):
        sys.stdout.write("browser=127.0.0.1:%d\n" % port)
    sys.stdout.write("tgt=%s refs=%d age=%ss last=%s path=%s\n"
                     % (url, len(s.get("els") or []), age,
                        s.get("last") or "-", s.get("path") or "-"))
    if s.get("dev"):
        sys.stdout.write("dev=%s\n" % s["dev"])
    if st.get("record"):
        rec = st["record"]
        sys.stdout.write("rec=%s steps=%d\n"
                         % (rec.get("name"), len(rec.get("steps") or [])))
    if args.has("check"):
        doc = bridge(request(st, args, "snap"))
        rows, _ = apply_snapshot(st, url, doc)
        old = {r["sig"] for r in (s.get("els") or [])}
        new = {r["sig"] for r in rows}
        sys.stdout.write("changed=%d\n" % len(old ^ new))
        save_state(st)


def parse_run(args):
    raw = args.pos
    if not raw:
        die("run needs steps: wp run \"click #3; type #4 hi\"")
    text = " ".join(raw) if len(raw) == 1 else " ; ".join(raw)
    steps = [s.strip() for s in text.split(";") if s.strip()]
    if not steps:
        die("run needs at least one step")
    return steps


def cmd_run(st, args):
    if st.get("record"):
        die("run is refused while recording: one action per command, so each "
            "step keeps its own change", 2)
    steps = parse_run(args)
    url = target_of(st, args)
    s = session(st, url)
    start = list(s.get("els") or [])
    ran = 0
    for i, step in enumerate(steps, 1):
        parts = shlex.split(step)
        if not parts:
            continue
        verb = parts[0]
        sub = Args(parts[1:], valued=("text", "testid", "id", "role", "name",
                                      "label", "placeholder", "x", "y",
                                      "key", "modifiers", "by"),
                   boolean=("submit", "verbose", "bounds"))
        for g in ("timeout", "settle"):
            if args.get(g):
                sub.val[g] = args.get(g)
        if verb == "snap":
            doc = bridge(request(st, sub, "snap"))
            apply_snapshot(st, url, doc)
            continue
        if verb in ("click", "tap"):
            rows = session(st, url).get("els") or []
            if sub.pos:
                row = parse_ref(sub.pos[0], rows)
                sel = selector_for(row, rows)
            else:
                sel = explicit_selector(sub, rows)
            if not sel:
                fail_run(i, verb, "no selector")
            doc = bridge(request(st, sub, "click", selector=sel))
        elif verb == "type":
            rows = session(st, url).get("els") or []
            if len(sub.pos) >= 2:
                row = parse_ref(sub.pos[0], rows)
                sel = selector_for(row, rows)
                text = sub.pos[1]
            elif sub.pos:
                sel = explicit_selector(sub, rows)
                text = sub.pos[0]
            else:
                fail_run(i, verb, "no field")
            if not sel:
                fail_run(i, verb, "no selector")
            doc = bridge(request(st, sub, "type", selector=sel, text=text,
                                 submit=bool(sub.has("submit"))))
        elif verb == "key":
            if not sub.pos:
                fail_run(i, verb, "no key")
            mods = [m for m in (sub.get("modifiers") or "").split(",") if m]
            doc = bridge(request(st, sub, "key", key=sub.pos[0], modifiers=mods))
        elif verb == "scroll":
            by = int(sub.pos[1]) if len(sub.pos) > 1 else 500
            if sub.pos and sub.pos[0] == "up":
                by = -abs(by)
            doc = bridge(request(st, sub, "scroll", by=by))
        elif verb == "open":
            if not sub.pos:
                fail_run(i, verb, "no url")
            doc = bridge(request(st, sub, "open", to=sub.pos[0]))
        elif verb == "wait":
            doc = bridge(request(st, sub, "wait", text=" ".join(sub.pos)))
        else:
            die("run: unknown step %r (click, type, key, scroll, open, wait, snap)" % verb)
        before = list(session(st, url).get("els") or [])
        rows, _ = apply_snapshot(st, url, doc)
        if not args.has("no-verify") and verb != "wait":
            plus, minus, tilde = diff_against(before, rows)
            if not plus and not minus and not tilde:
                sys.stdout.write("! step %d (%s) changed nothing\n" % (i, verb))
                save_state(st)
                die("stopped at step %d" % i, 1)
        ran += 1
        if args.has("verbose"):
            sys.stdout.write("ok step %d (%s)\n" % (i, verb))
    final = session(st, url).get("els") or []
    sys.stdout.write("ok %d steps\n" % ran)
    plus, minus, tilde = diff_against(start, final)
    print_delta(final, plus, minus, tilde, want_bounds=args.has("bounds"))
    save_state(st)


def fail_run(i, verb, why):
    die("step %d (%s): %s" % (i, verb, why), 2)


def cmd_use(st, args):
    if not args.pos:
        die("use needs a url: wp use http://localhost:3000")
    raw = args.pos[0]
    url = raw
    if raw.startswith("cdp:"):
        url = args.pos[1] if len(args.pos) > 1 else st.get("target")
        if not url:
            die("use cdp:<endpoint> also needs the app url: wp use cdp:http://127.0.0.1:9222 http://localhost:3000")
    if not re.match(r"^[a-z]+://", url or ""):
        url = "http://" + url
    s = session(st, url, create=True)
    st["target"] = url
    if raw.startswith("cdp:"):
        s["cdp"] = raw[4:]
        s["mode"] = "cdp"
    if args.get("headed"):
        s["mode"] = "headed"
    if args.get("viewport"):
        s["viewport"] = args.get("viewport")
    save_state(st)
    sys.stdout.write("tgt=%s\n" % url)
    if s.get("cdp"):
        sys.stdout.write("cdp=%s\n" % s["cdp"])


# ------------------------------------------------------------------- setup

DEV_SCRIPTS = ("dev", "start", "serve", "develop")


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def project_dir(args, st=None, take_pos=False):
    if take_pos and args.pos:
        return os.path.abspath(args.pos[0])
    if st and st.get("project"):
        return st["project"]
    return os.path.abspath(".")


def candidates(root):
    """What the project says its dev server probably is. Never a decision."""
    out = []
    pkg = read_text(os.path.join(root, "package.json"))
    scripts = {}
    if pkg:
        try:
            scripts = (json.loads(pkg) or {}).get("scripts") or {}
        except ValueError:
            out.append("package.json: cannot parse it")
    for name in DEV_SCRIPTS:
        if name in scripts:
            out.append("npm run %s   (%s)" % (name, scripts[name]))
    if os.path.exists(os.path.join(root, "index.html")):
        out.append("npx serve .   (a plain HTML page, no package.json script)")
    if os.path.exists(os.path.join(root, "next.config.js")) or \
            os.path.exists(os.path.join(root, "next.config.ts")) or \
            os.path.exists(os.path.join(root, "next.config.mjs")):
        out.append("next dev")
    return out


def playwright_status(root):
    for name in ("playwright", "@playwright/test"):
        if os.path.isdir(os.path.join(root, "node_modules", name)):
            return "ok", name
    pkg = read_text(os.path.join(root, "package.json"))
    if pkg and re.search(r'"(playwright|@playwright/test)"\s*:', pkg):
        return "warn", "in package.json but not installed (run npm install)"
    return "warn", "missing (npm install -D playwright && npx playwright install chromium)"


def cmd_setup(st, args):
    root = project_dir(args, take_pos=True)
    url = args.get("url")
    dev = args.get("dev")
    found = candidates(root)
    if not url or not dev:
        sys.stdout.write("setup: %s\n" % root)
        for line in found:
            sys.stdout.write("  candidate dev server: %s\n" % line)
        if not found:
            sys.stdout.write("  candidate dev server: none found\n")
        sys.stdout.write("ask the user, then run:\n")
        sys.stdout.write('  wp setup %s --dev "npm run dev" --url http://localhost:3000\n'
                         % ("." if not args.pos else args.pos[0]))
        if not url:
            sys.stdout.write("question 1: which command starts the dev server?\n")
        if not dev:
            sys.stdout.write("question 2: which URL does it serve?\n")
        die("setup needs the dev command and the url, both from the user", 3)
    if not re.match(r"^[a-z]+://", url):
        url = "http://" + url
    status, note = playwright_status(root)
    if args.has("dry-run"):
        sys.stdout.write("would store: url=%s dev=%s\n" % (url, dev))
        sys.stdout.write("playwright: %s (%s)\n" % (status, note))
        return
    s = session(st, url, create=True)
    s["dev"] = dev
    st["target"] = url
    st["project"] = root
    save_state(st)
    sys.stdout.write("ok url=%s\n" % url)
    sys.stdout.write("ok dev=%s\n" % dev)
    sys.stdout.write("playwright: %s (%s)\n" % (status, note))
    sys.stdout.write("next: start the dev server, then wp snap\n")


# ------------------------------------------------------------------- tests

def flows_dir():
    return os.path.join(os.path.dirname(state_path()), "flows")


def flow_path(name):
    return os.path.join(flows_dir(), re.sub(r"[^A-Za-z0-9_.-]", "_", name) + ".json")


def load_flow(name):
    p = flow_path(name)
    if not os.path.exists(p):
        die("no recorded flow %r (wp test record %s first)" % (name, name))
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        die("cannot read %s: %s" % (p, e))


def save_flow(flow):
    p = flow_path(flow["name"])
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(flow, f, ensure_ascii=False, indent=1)
    return p


def playwright_config_present(root):
    for name in ("playwright.config.ts", "playwright.config.js",
                 "playwright.config.mjs", "playwright.config.cjs"):
        if os.path.exists(os.path.join(root, name)):
            return name
    return None


CONFIG_TS = """import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  use: { baseURL: '%s' },
});
"""


def ensure_line(path, line, dry, report):
    """Add one line to a file if it is not there. Returns True when changed."""
    text = read_text(path)
    if re.search(r"^\s*%s\s*$" % re.escape(line), text, re.M):
        report("ok", path, "already ignores %s" % line)
        return False
    new = (text.rstrip("\n") + "\n" + line + "\n") if text else (line + "\n")
    if not dry:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
    report("added", path, line)
    return True


def cmd_test_init(st, args):
    root = project_dir(args, st, take_pos=True)
    url = args.get("url") or st.get("target")
    dry = args.has("dry-run")
    changes = []

    def report(status, path, note):
        rel = os.path.relpath(path, root) if os.path.isabs(path) else path
        sys.stdout.write("%s: %s (%s)\n" % (rel, status, note))
        if status == "added":
            changes.append(status)

    if not url:
        sys.stdout.write("ask the user which URL the app runs on, then:\n")
        sys.stdout.write("  wp test init . --url http://localhost:3000\n")
        die("no url for the tests", 3)
    if not re.match(r"^[a-z]+://", url):
        url = "http://" + url

    tests = os.path.join(root, "tests")
    if os.path.isdir(tests):
        report("ok", tests, "the folder exists")
    else:
        if not dry:
            os.makedirs(tests, exist_ok=True)
        report("added", tests, "created")

    cfg = playwright_config_present(root)
    if cfg:
        report("ok", os.path.join(root, cfg), "left as it is")
    else:
        target = os.path.join(root, "playwright.config.ts")
        if not dry:
            with open(target, "w", encoding="utf-8") as f:
                f.write(CONFIG_TS % url)
        report("added", target, "testDir ./tests, baseURL %s" % url)

    ensure_line(os.path.join(root, ".gitignore"), ".web-pilot/", dry, report)

    status, note = playwright_status(root)
    if status == "ok":
        sys.stdout.write("@playwright/test: ok (%s)\n" % note)
    else:
        sys.stdout.write("@playwright/test: warn (%s)\n" % note)

    s = session(st, url, create=True)
    s["dev"] = s.get("dev") or args.get("dev") or ""
    st["target"] = url
    if not dry:
        save_state(st)
    if not changes:
        sys.stdout.write("nothing to change\n")


def cmd_test_record(st, args):
    if not args.pos:
        die("record needs a name: wp test record login")
    name = args.pos[0]
    url = target_of(st, args)
    rec = {"name": name, "url": url, "steps": [],
           "success": args.get("success") or "", "start": args.get("start") or ""}
    s = session(st, url)
    if not rec["start"] and s.get("els"):
        names = [r.get("name") for r in s["els"] if r.get("name")]
        rec["start"] = names[0] if names else ""
    st["record"] = rec
    save_state(st)
    sys.stdout.write("rec %s\n" % name)
    if not rec["success"]:
        sys.stdout.write('! no --success: replay will not check the end state\n')


def cmd_test_stop(st, args):
    rec = st.get("record")
    if not rec:
        die("nothing is being recorded (wp test record <name> first)")
    if not rec.get("steps"):
        die("nothing was recorded: act on the page between record and stop")
    path = save_flow(rec)
    sys.stdout.write("saved %s: %d steps\n" % (rec["name"], len(rec["steps"])))
    if not rec.get("success"):
        sys.stdout.write("! no --success was given: the flow has no end-state check\n")
    st["record"] = None
    save_state(st)


def js_str(text):
    return "'" + str(text).replace("\\", "\\\\").replace("'", "\\'") + "'"


def locator_expr(sel):
    """A Playwright locator for a recorded selector, or None."""
    if not sel:
        return None
    if "testid" in sel:
        return "page.getByTestId(%s)" % js_str(sel["testid"])
    if "id" in sel:
        return "page.locator(%s)" % js_str("#" + sel["id"])
    if "role" in sel:
        if sel.get("name"):
            return "page.getByRole(%s, { name: %s })" % (
                js_str(sel["role"]), js_str(sel["name"]))
        return "page.getByRole(%s)" % js_str(sel["role"])
    if "label" in sel:
        return "page.getByLabel(%s)" % js_str(sel["label"])
    if "placeholder" in sel:
        return "page.getByPlaceholder(%s)" % js_str(sel["placeholder"])
    if "text" in sel:
        return "page.getByText(%s)" % js_str(sel["text"])
    return None


def step_lines(step, todo):
    """Playwright lines for one recorded step; unmappable parts become TODOs."""
    out = []
    action = step.get("action")
    sel = step.get("selector")
    loc = locator_expr(sel)
    if action == "open":
        out.append("await page.goto(%s);" % js_str(step.get("to")))
    elif action == "click":
        if loc:
            out.append("await %s.click();" % loc)
        else:
            todo.append("click at a point: give the control a data-testid, then re-record")
            out.append("// TODO: a click recorded by position, not by a selector")
    elif action == "type":
        if loc:
            out.append("await %s.fill(%s);" % (loc, js_str(step.get("text", ""))))
        else:
            todo.append("type into a field with no selector")
            out.append("// TODO: a field with no selector")
        if step.get("submit"):
            out.append("await page.keyboard.press('Enter');")
    elif action == "key":
        combo = "+".join(list(step.get("modifiers") or []) + [step.get("key")])
        out.append("await page.keyboard.press(%s);" % js_str(combo))
    elif action == "scroll":
        out.append("await page.mouse.wheel(0, %d);" % int(step.get("by") or 0))
    else:
        todo.append("unknown step %r" % action)
    for word in (step.get("expect") or [])[:2]:
        out.append("await expect(page.getByText(%s)).toBeVisible();" % js_str(word))
    return out


def cmd_test_gen(st, args):
    if not args.pos:
        die("gen needs a flow name: wp test gen login")
    name = args.pos[0]
    flow = load_flow(name)
    root = project_dir(args, st, take_pos=bool(args.pos[1:]))
    tests = args.get("dir") or os.path.join(root, "tests")
    js = args.has("js")
    ext = "spec.js" if js else "spec.ts"
    path = os.path.join(tests, "%s.%s" % (name, ext))
    if os.path.exists(path) and not args.has("force"):
        die("%s exists; pass --force to overwrite" % os.path.relpath(path, root))
    todo = []
    body = []
    for step in flow.get("steps") or []:
        body.extend(step_lines(step, todo))
    start = flow.get("url") or ""
    steps = flow.get("steps") or []
    lines = ["import { test, expect } from '@playwright/test';", "",
             "test(%s, async ({ page }) => {" % js_str(name)]
    if start and not (steps and steps[0].get("action") == "open"):
        lines.append("  await page.goto(%s);" % js_str(start))
    for line in body:
        lines.append("  " + line)
    success = flow.get("success")
    if success:
        last = ("  await expect(page.getByText(%s)).toBeVisible();" % js_str(success))
        if not lines or lines[-1] != last:
            lines.append(last)
    else:
        lines.append("  // TODO: no --success was recorded: add the end-state expect")
    lines.append("});")
    text = "\n".join(lines) + "\n"
    if args.has("dry-run"):
        sys.stdout.write(text)
        return
    os.makedirs(tests, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    sys.stdout.write("wrote %s: %d steps, %d lines\n"
                     % (os.path.relpath(path, root), len(flow.get("steps") or []),
                        len(lines)))
    if todo:
        sys.stdout.write("! %d step(s) became a TODO: %s\n" % (len(todo), todo[0]))


def test_file_for(name, root, args):
    tests = args.get("dir") or os.path.join(root, "tests")
    for ext in ("spec.ts", "spec.js"):
        p = os.path.join(tests, "%s.%s" % (name, ext))
        if os.path.exists(p):
            return p
    return os.path.join(tests, "%s.spec.ts" % name)


def cmd_test_run(st, args):
    if not args.pos:
        die("run needs a flow name: wp test run login")
    name = args.pos[0]
    load_flow(name)
    root = project_dir(args, st, take_pos=bool(args.pos[1:]))
    path = test_file_for(name, root, args)
    if not os.path.exists(path):
        die("%s does not exist; wp test gen %s first" % (path, name))
    status, note = playwright_status(root)
    if status != "ok":
        die("@playwright/test is not installed: %s" % note)
    started = time.time()
    cmd = ["npx", "--no-install", "playwright", "test", os.path.relpath(path, root)]
    p = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=max(120, timeout_of(args) * 10))
    took = int(time.time() - started)
    out = p.stdout.decode("utf-8", "replace")
    if p.returncode == 0:
        sys.stdout.write("pass %s (%ds)\n" % (name, took))
        return
    reason = ""
    for line in out.splitlines():
        if re.search(r"Error:|expect\(|Expected|Timed out", line):
            reason = clean(line, 160)
            break
    if args.has("verbose"):
        sys.stdout.write(out[-4000:] + "\n")
    sys.stdout.write("fail %s (%ds): %s\n" % (name, took, reason or "see --verbose"))
    raise Fail("test failed", 1)


def cmd_test_list(st, args):
    d = flows_dir()
    names = sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json")) if os.path.isdir(d) else []
    if not names:
        sys.stdout.write("no flows\n")
        return
    for n in names:
        flow = load_flow(n)
        flag = "" if flow.get("success") else " !no-success"
        sys.stdout.write("%s %d steps%s\n" % (n, len(flow.get("steps") or []), flag))


def words_on_screen(rows):
    return [clean(r.get("name"), 0) for r in rows if r.get("name")]


def cmd_test_replay(st, args):
    if not args.pos:
        die("replay needs a flow name: wp test replay login")
    name = args.pos[0]
    flow = load_flow(name)
    url = flow.get("url") or target_of(st, args)
    st["target"] = url
    session(st, url, create=True)
    started = time.time()
    doc = bridge(request(st, args, "open", to=url))
    rows, _ = apply_snapshot(st, url, doc)
    start = flow.get("start")
    if start and not args.has("no-start-check") and start not in words_on_screen(rows):
        sys.stdout.write('fail %s (0s): not on the start screen ("%s" is not there)\n'
                         % (name, clean(start, 40)))
        save_state(st)
        raise Fail("replay failed", 1)
    for i, step in enumerate(flow.get("steps") or [], 1):
        sel = step.get("selector")
        action = step.get("action")
        req = request(st, args, action if action != "open" else "open")
        if action == "click":
            req = request(st, args, "click", selector=sel)
        elif action == "type":
            req = request(st, args, "type", selector=sel, text=step.get("text", ""),
                          submit=bool(step.get("submit")))
        elif action == "key":
            req = request(st, args, "key", key=step.get("key"),
                          modifiers=step.get("modifiers") or [])
        elif action == "scroll":
            req = request(st, args, "scroll", by=int(step.get("by") or 0))
        elif action == "open":
            req = request(st, args, "open", to=step.get("to"))
        else:
            die("flow %r has an unknown step %r" % (name, action))
        try:
            doc = bridge(req)
        except Fail as e:
            took = int(time.time() - started)
            sys.stdout.write("fail %s (%ds): step %d (%s) %s\n"
                             % (name, took, i, action, e.msg))
            raise Fail("replay failed", 1)
        rows, _ = apply_snapshot(st, url, doc)
        words = words_on_screen(rows)
        for want in step.get("expect") or []:
            if want not in words:
                took = int(time.time() - started)
                sys.stdout.write('fail %s (%ds): step %d (%s) "%s" is not on screen\n'
                                 % (name, took, i, action, clean(want, 40)))
                raise Fail("replay failed", 1)
    success = flow.get("success")
    if success:
        words = words_on_screen(rows)
        if success not in words:
            took = int(time.time() - started)
            sys.stdout.write('fail %s (%ds): "%s" is not on screen at the end\n'
                             % (name, took, clean(success, 40)))
            raise Fail("replay failed", 1)
    else:
        sys.stdout.write("! no --success in this flow: only the steps were checked\n")
    save_state(st)
    sys.stdout.write("pass %s (%ds)\n" % (name, int(time.time() - started)))


# -------------------------------------------------------------------- main

USAGE = """wp - drive a running web app with the fewest tokens

  wp use <url>                       remember the app (or: wp use cdp:<endpoint> <url>)
  wp setup [dir] --dev CMD --url URL which dev server, which url (asks, never guesses)
  wp snap                            the page, numbered
  wp click #3                        act on a ref, get only what changed
  wp type #4 "a@b.io" [--submit]     replace a field's value
  wp scroll down|up [px] | wp scroll #5   scroll, or bring a control into view
  wp key enter [--modifiers control]  a key, with modifiers
  wp open /settings                  navigate, and see what changed
  wp wait "Saved"                    wait for words to appear, then settle
  wp shot <file> [--full]            a screenshot
  wp find save                       matching lines from the last snapshot
  wp run "click #3; type #4 hi; key enter"   several steps, one diff
  wp state [--check]                 what this session remembers
  wp stop                            close the browser this session opened
  wp test init|record|stop|gen|run|list|replay   Playwright tests, only when asked

Flags: --testid --id --role --name --label --placeholder --text --x --y (a
selector instead of a ref), --verbose, --bounds, --settle MS, --timeout S,
--viewport WxH, --headed, --cdp ENDPOINT.

Exit codes: 0 ok, 1 page or connection failure, 2 usage or bad ref,
3 a question to ask the user. Every failure is one line on stderr: err: ...
"""


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        sys.stdout.write(USAGE)
        return 0
    if argv[0] in ("-V", "--version"):
        sys.stdout.write("wp %s\n" % VERSION)
        return 0
    verb = argv[0]
    rest = argv[1:]
    st = load_state()
    if verb == "use":
        cmd_use(st, Args(rest, valued=("viewport",), boolean=("headed",)))
    elif verb == "snap":
        cmd_snap(st, Args(rest, boolean=("raw", "bounds")))
    elif verb in ("click", "tap"):
        cmd_click(st, Args(rest, valued=("testid", "id", "role", "name", "label",
                                         "placeholder", "text", "x", "y"),
                           boolean=("verbose", "bounds")))
    elif verb == "type":
        cmd_type(st, Args(rest, valued=("testid", "id", "role", "name", "label",
                                        "placeholder", "text"),
                          boolean=("submit", "verbose", "bounds")))
    elif verb == "key":
        cmd_key(st, Args(rest, valued=("modifiers",), boolean=("verbose", "bounds")))
    elif verb == "scroll":
        cmd_scroll(st, Args(rest, valued=("by",), boolean=("verbose", "bounds")))
    elif verb == "open":
        cmd_open(st, Args(rest, boolean=("verbose", "bounds")))
    elif verb == "wait":
        cmd_wait(st, Args(rest, boolean=("verbose", "bounds")))
    elif verb in ("shot", "screenshot"):
        cmd_shot(st, Args(rest, boolean=("full",)))
    elif verb == "find":
        cmd_find(st, Args(rest))
    elif verb in ("stop", "quit"):
        cmd_stop(st, Args(rest))
    elif verb == "state":
        cmd_state(st, Args(rest, boolean=("check",)))
    elif verb == "run":
        cmd_run(st, Args(rest, valued=("settle", "timeout"),
                         boolean=("verbose", "bounds", "no-verify")))
    elif verb == "setup":
        cmd_setup(st, Args(rest, valued=("url", "dev"), boolean=("dry-run",)))
    elif verb == "test":
        if not rest:
            die("test needs one of: init, record, stop, gen, run, list, replay")
        sub = rest[0]
        tail = rest[1:]
        if sub == "init":
            cmd_test_init(st, Args(tail, valued=("url", "dev"), boolean=("dry-run",)))
        elif sub == "record":
            cmd_test_record(st, Args(tail, valued=("success", "start")))
        elif sub == "stop":
            cmd_test_stop(st, Args(tail))
        elif sub == "gen":
            cmd_test_gen(st, Args(tail, valued=("dir",), boolean=("js", "force", "dry-run")))
        elif sub == "run":
            cmd_test_run(st, Args(tail, valued=("dir",), boolean=("verbose",)))
        elif sub == "list":
            cmd_test_list(st, Args(tail))
        elif sub == "replay":
            cmd_test_replay(st, Args(tail))
        else:
            die("unknown test command %r" % sub)
    else:
        die("unknown command %r (wp --help)" % verb)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Fail as e:
        sys.stderr.write("err: %s\n" % e.msg)
        sys.exit(e.code)
    except KeyboardInterrupt:
        sys.exit(130)
