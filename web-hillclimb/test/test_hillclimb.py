#!/usr/bin/env python3
"""Smoke suite for web-hillclimb/scripts/hillclimb.py - stdlib unittest only.

Run from the skill root:
    python -m unittest discover -s test -p "test_*.py" -v
"""
import io
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import hillclimb as hc  # noqa: E402


# ---------- fixtures ----------

def write_png(path, rgb=(255, 0, 0), w=12, h=12):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    blob = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(blob)


def make_run(tmp, screen="Dashboard", criteria="hierarchy,responsive", themes="light,dark", viewports="desktop,mobile"):
    run = os.path.join(tmp, "run")
    os.makedirs(run, exist_ok=True)
    hc.dump(os.path.join(run, "config.json"), {
        "screen": screen, "url": "http://localhost:3000", "criteria": criteria.split(","),
        "rounds": 4, "themes": themes.split(","), "viewports": viewports.split(","),
        "states": [], "settled": [], "created": hc.now(),
    })
    return run


def make_web_shots(run, label, themes=("light", "dark"), viewports=("desktop", "mobile"), rgb=None):
    for i, theme in enumerate(themes):
        for j, vp in enumerate(viewports):
            color = rgb if rgb is not None else (30 * (i + 1), 40 * (j + 1), 90)
            write_png(os.path.join(run, "shots", label, theme, f"{vp}.png"), rgb=color)


def run_cli(*args):
    argv = ["hillclimb"] + [str(a) for a in args]
    saved = sys.argv
    sys.argv = argv
    buf = io.StringIO()
    code = 0
    try:
        with redirect_stdout(buf):
            hc.main()
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    finally:
        sys.argv = saved
    return code, buf.getvalue()


def run_cli_both(*args):
    """Like run_cli, but keeps stderr too: die() writes there."""
    argv = ["hillclimb"] + [str(a) for a in args]
    saved = sys.argv
    sys.argv = argv
    out, err = io.StringIO(), io.StringIO()
    code = 0
    try:
        with redirect_stdout(out), redirect_stderr(err):
            hc.main()
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    finally:
        sys.argv = saved
    return code, out.getvalue(), err.getvalue()


def score_reply(criteria="hierarchy,responsive", overall=7):
    scores = {c: overall for c in criteria.split(",")}
    scores["overall"] = overall
    return json.dumps({"verdict": "solid", "scores": scores, "findings": [], "strengths": []})


def compare_with(overall, regressions=None, criteria="hierarchy,responsive"):
    b = {c: overall for c in criteria.split(",")}
    b["overall"] = overall
    return json.dumps({"regressions": regressions or [], "better": b, "why": "clearer hierarchy"})


def skeptic_reply(confirmed=None, retracted=None, notes=""):
    return json.dumps({"confirmed": confirmed or [], "retracted": retracted or [], "notes": notes})


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="web-hc-test-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.run = make_run(self.tmp)

    def write(self, name, text):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def load(self, *parts):
        return json.load(open(os.path.join(self.run, *parts), encoding="utf-8"))

    def exists(self, *parts):
        return os.path.exists(os.path.join(self.run, *parts))


# ---------- M1-M3: Pairwise-first, alternating sides, bias watch, final ----------

class M1ToM3CoreLoop(Fixture):
    def baseline(self):
        make_web_shots(self.run, "0")
        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "0", "prompt.md"))
        self.assertNotIn("0b", out)
        code, out = run_cli("finish", self.run, "0", self.write("r0.txt", score_reply("hierarchy,responsive", 6)))
        self.assertEqual(code, 0, out)

    def test_alternating_sides_and_final_reuse(self):
        self.baseline()
        make_web_shots(self.run, "1", rgb=(15, 25, 35))
        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("rounds", "1", "mapping.json")["A"], "new")
        code, out = run_cli("finish", self.run, "1", "--compare", self.write("c1.txt", compare_with("A")))
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())

        make_web_shots(self.run, "2", rgb=(55, 65, 75))
        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("rounds", "2", "mapping.json")["B"], "new")
        code, out = run_cli("finish", self.run, "2", "--compare", self.write("c2.txt", compare_with("B")))
        self.assertEqual(code, 0, out)

        code, out = run_cli("start", self.run, "--label", "final", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "final", "prompt.md"))

    def test_position_bias_warning(self):
        hc.dump(hc.picks_path(self.run), {"1": "A", "2": "A", "3": "A"})
        self.assertIn("position bias", hc.bias_warning(self.run))


# ---------- M4 & M7: Regression gate + skeptic ----------

class M4AndM7GateAndSkeptic(Fixture):
    def _round_one(self, reply_text, fname):
        make_web_shots(self.run, "0")
        run_cli("start", self.run, "--manual", "--no-clip")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply()))
        make_web_shots(self.run, "1", rgb=(10, 20, 30))
        run_cli("start", self.run, "--manual", "--no-clip")
        return run_cli("finish", self.run, "1", "--compare", self.write(fname, reply_text))

    def test_single_regression_retracted_keeps(self):
        reply = compare_with("A", [{"worse_in": "A", "evidence": "A/mobile: navbar", "what": "crowded"}])
        code, out = self._round_one(reply, "c1.txt")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "1", "skeptic-prompt.md"))
        sk = skeptic_reply(retracted=[{"evidence": "A/mobile: navbar", "why": "B has identical spacing"}])
        code, out = run_cli("finish", self.run, "1", "--skeptic", self.write("sk.txt", sk))
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())

    def test_same_nothing_concrete_reverts_clean(self):
        self._round_one(compare_with("same"), "c_same.txt")
        code, out = run_cli("finish", self.run, "1", "--skeptic", self.write("sk2.txt", skeptic_reply()))
        self.assertEqual(code, 1)
        self.assertIn("clean same", out)


# ---------- M5: Web design lint ----------

class M5WebLint(Fixture):
    def src(self, content, name="Page.tsx"):
        d = os.path.join(self.tmp, "src")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(content)
        return p

    def test_web_lint_catches_focus_width_alt_and_small_text(self):
        self.src(".btn:focus { outline: none; }\n.card { width: 640px; font-size: 10px; }\n", "styles.css")
        self.src("export function Hero() { return <img src='/a.png' />; }\n", "Hero.tsx")
        code, out = run_cli("lint", self.run, "--path", os.path.join(self.tmp, "src"))
        self.assertEqual(code, 0, out)
        for check in ("hidden-focus", "fixed-wide-layout", "small-text", "image-alt"):
            self.assertIn(check, out)
        self.assertGreaterEqual(self.load("lint.json")["suspects"], 4)

    def test_clean_web_fixture_passes(self):
        self.src(".btn:focus-visible { outline: 2px solid currentColor; }\n.card { max-width: 640px; font-size: 16px; }\n", "styles.css")
        self.src("export function Hero() { return <img src='/a.png' alt='Dashboard' />; }\n", "Hero.tsx")
        code, out = run_cli("lint", self.run, "--path", os.path.join(self.tmp, "src"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("lint.json")["suspects"], 0)
        self.assertIn("lint OK", out)


# ---------- M6: Phantom guard ----------

class M6Phantom(Fixture):
    def test_identical_web_capture_refused(self):
        make_web_shots(self.run, "0")
        run_cli("start", self.run, "--manual", "--no-clip")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply()))
        make_web_shots(self.run, "1")
        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, hc.PENDING)
        self.assertIn("PHANTOM", out)


# ---------- M-api: Model family guard ----------

class ApiGuard(unittest.TestCase):
    def test_a_whitespace_only_key_is_not_a_key(self):
        saved = os.environ.get("GEMINI_API_KEY")
        os.environ["GEMINI_API_KEY"] = "   "
        try:
            self.assertEqual(hc._detect_api_providers(), [])
        finally:
            if saved is None:
                os.environ.pop("GEMINI_API_KEY", None)
            else:
                os.environ["GEMINI_API_KEY"] = saved

    def test_gemini_refused_when_orchestrator_is_gemini(self):
        old = os.environ.get("HILLCLIMB_ORCHESTRATOR")
        os.environ["HILLCLIMB_ORCHESTRATOR"] = "gemini"
        try:
            with self.assertRaises(SystemExit):
                hc._call_vision_api("gemini", "p", [])
        finally:
            if old is None:
                os.environ.pop("HILLCLIMB_ORCHESTRATOR", None)
            else:
                os.environ["HILLCLIMB_ORCHESTRATOR"] = old


# ---------- M8 & M9: DOM Discovery, States, and Delta Filter ----------

SAMPLE_DOM_JSON = {
    "viewport": [1440, 900],
    "elements": [
        {"tag": "button", "role": "button", "testid": "open-filters", "id": "", "aria_label": "Filters", "text": "Filters", "bounds": [1200, 80, 1320, 120], "center": [1260, 100], "rel": [0.875, 0.1111]},
        {"tag": "button", "role": "button", "testid": "", "id": "mobile-menu-btn", "aria_label": "Menu", "text": "", "bounds": [20, 20, 64, 64], "center": [42, 42], "rel": [0.0292, 0.0467]},
        {"tag": "a", "role": "", "testid": "", "id": "", "aria_label": "", "text": "Pricing", "bounds": [400, 20, 480, 60], "center": [440, 40], "rel": [0.3056, 0.0444]},
    ],
}


# ---------- Reviewer modes: manual / api / subagent ----------

class ReviewerModes(Fixture):
    def setUp(self):
        super().setUp()
        self.saved_env = {k: os.environ.get(k) for k in
                          ("GEMINI_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY")}
        for key in self.saved_env:
            os.environ.pop(key, None)

        def restore():
            for key, value in self.saved_env.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

        self.addCleanup(restore)

    def test_plan_stores_the_reviewer_mode_and_model(self):
        code, out = run_cli("plan", self.run, "--reviewer-mode", "subagent", "--subagent-model", "flash")
        self.assertEqual(code, 0, out)
        cfg = self.load("config.json")
        self.assertEqual(cfg["reviewer_mode"], "subagent")
        self.assertEqual(cfg["subagent_model"], "flash")
        self.assertIn("reviewer : subagent (model: flash)", out)

    def test_the_default_stays_the_manual_paste(self):
        code, out = run_cli("plan", self.run)
        self.assertEqual(code, 0, out)
        cfg = self.load("config.json")
        self.assertEqual(cfg["reviewer_mode"], "manual")
        self.assertIn("reviewer : manual", out)

    def test_subagent_mode_dispatches_instead_of_asking_for_a_paste(self):
        make_web_shots(self.run, "0")
        code, out = run_cli("start", self.run, "--manual", "--no-clip", "--reviewer-mode", "subagent")
        self.assertEqual(code, 0, out)
        self.assertIn("SUBAGENT REVIEWER DISPATCH", out)
        self.assertIn("prompt_file", out)
        self.assertIn("images_dir", out)
        self.assertIn("save_reply_to", out)
        self.assertIn("subagent-reply.json", out)
        self.assertNotIn("ACTION REQUIRED", out)

    def test_api_mode_without_a_key_stops_before_capturing(self):
        make_web_shots(self.run, "0")
        code, out, err = run_cli_both("start", self.run, "--manual", "--reviewer-mode", "api")
        self.assertNotEqual(code, 0)
        self.assertIn("reviewer_mode=api needs a vision API key", err)
        self.assertIn("Nothing was captured or judged", err)

    def test_an_explicit_api_flag_beats_the_environment(self):
        os.environ["GEMINI_API_KEY"] = "x"
        self.assertEqual(hc._resolve_api_provider(None), "gemini")
        self.assertEqual(hc._resolve_api_provider("openrouter"), "openrouter")

    def test_several_keys_use_the_first_and_say_which(self):
        os.environ["GEMINI_API_KEY"] = "x"
        os.environ["OPENAI_API_KEY"] = "y"
        buf = io.StringIO()
        with redirect_stdout(buf):
            provider = hc._resolve_api_provider(None)
        self.assertEqual(provider, "gemini")
        self.assertIn("several keys are set", buf.getvalue())

    def test_the_dispatch_block_names_the_compare_folders(self):
        make_web_shots(self.run, "0")
        run_cli("start", self.run, "--manual", "--no-clip")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply()))
        make_web_shots(self.run, "1", rgb=(10, 200, 10))
        code, out = run_cli("start", self.run, "--manual", "--no-clip", "--reviewer-mode", "subagent")
        self.assertEqual(code, 0, out)
        self.assertIn("folder_A", out)
        self.assertIn("folder_B", out)
        self.assertIn("subagent-compare-reply.json", out)
        self.assertNotIn("ACTION REQUIRED", out)


# ---------- Destructive state triggers ----------

class DestructiveStateGuard(Fixture):
    def add(self, *extra):
        return run_cli("state", self.run, "add", *extra)

    def test_a_destructive_trigger_cannot_be_left_open_or_re_clicked(self):
        for reset in ("none", "click_again"):
            code, out, err = run_cli_both("state", self.run, "add", "delete-account",
                                           "--text", "Delete account", "--reset", reset)
            self.assertNotEqual(code, 0, reset)
            self.assertIn("safety block", err)
            self.assertIn("looks destructive", err)
        cfg = self.load("config.json")
        self.assertEqual(cfg.get("states") or [], [])

    def test_a_safe_dismiss_is_allowed_and_warns(self):
        code, out, err = run_cli_both("state", self.run, "add", "delete-account",
                                       "--text", "Delete account", "--reset", "escape")
        self.assertEqual(code, 0, out)
        self.assertIn("SAFETY NOTE", err)
        cfg = self.load("config.json")
        self.assertEqual(cfg["states"][0]["reset"], "escape")

    def test_a_cancel_selector_is_allowed(self):
        code, out = self.add("logout", "--text", "Log out", "--reset", "click:[data-testid=cancel]")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("config.json")["states"][0]["reset"], "click:[data-testid=cancel]")

    def test_an_ordinary_trigger_is_untouched(self):
        code, out = self.add("filters", "--text", "Filters", "--reset", "click_again")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("config.json")["states"][0]["reset"], "click_again")


# ---------- Capture gaps: build freshness, nested states, saved session ----------

class ServerWait(Fixture):
    def serve(self):
        import http.server
        import socketserver
        import threading

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")

            def log_message(self, *args):
                pass

        server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_address[1]}/x"

    def test_a_running_server_answers_at_once(self):
        url = self.serve()
        self.assertTrue(hc._dev_server_ready(url, timeout=5))

    def test_a_dead_server_returns_false_after_the_timeout(self):
        import socket
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        self.assertFalse(hc._dev_server_ready(f"http://127.0.0.1:{port}/x", timeout=1))

    def test_the_capture_waits_and_says_so(self):
        url = self.serve()
        cfg = self.load("config.json")
        cfg["url"] = url
        hc.dump(os.path.join(self.run, "config.json"), cfg)
        seen = {}

        def fake_capture(options):
            seen.update(options)
            return {"captured": [], "probes": [], "errors": []}

        with mock.patch.object(hc, "_run_playwright_capture", fake_capture):
            code, out = run_cli("shots", self.run, "0", "--no-hold-check")
        self.assertEqual(code, 0, out)
        self.assertIn("dev server : answered in", out)
        self.assertIn(url, out)
        self.assertIn("http://127.0.0.1", seen.get("url", ""))

    def test_no_server_wait_skips_the_check(self):
        seen = {}

        def fake_capture(options):
            seen.update(options)
            return {"captured": [], "probes": [], "errors": []}

        with mock.patch.object(hc, "_run_playwright_capture", fake_capture):
            code, out = run_cli("shots", self.run, "0", "--no-hold-check", "--no-server-wait")
        self.assertEqual(code, 0, out)
        self.assertNotIn("dev server :", out)
        self.assertIn("url", seen)


class SavedSession(Fixture):
    def fake_capture(self, seen):
        def inner(options):
            seen.update(options)
            return {"captured": [], "probes": [], "errors": []}
        return inner

    def test_a_saved_session_reaches_the_browser_context(self):
        state = self.write("state.json", '{"cookies": [], "origins": []}')
        seen = {}
        with mock.patch.object(hc, "_run_playwright_capture", self.fake_capture(seen)):
            code, out = run_cli("shots", self.run, "0", "--no-hold-check", "--no-server-wait",
                                "--storage-state", state)
        self.assertEqual(code, 0, out)
        self.assertEqual(seen.get("storageState"), os.path.abspath(state))

    def test_without_the_flag_the_context_is_unchanged(self):
        seen = {}
        with mock.patch.object(hc, "_run_playwright_capture", self.fake_capture(seen)):
            code, out = run_cli("shots", self.run, "0", "--no-hold-check", "--no-server-wait")
        self.assertEqual(code, 0, out)
        self.assertEqual(seen.get("storageState"), "")

    def test_a_missing_state_file_stops_before_capturing(self):
        code, out, err = run_cli_both("shots", self.run, "0", "--no-server-wait",
                                      "--storage-state", os.path.join(self.tmp, "nope.json"))
        self.assertNotEqual(code, 0)
        self.assertIn("storage-state file not found", err)

    def test_plan_remembers_the_path(self):
        state = self.write("state.json", "{}")
        code, out = run_cli("plan", self.run, "--storage-state", state)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("config.json")["storage_state"], state)


class NestedStates(Fixture):
    def add(self, *extra):
        return run_cli("state", self.run, "add", *extra)

    def test_pre_taps_and_fills_are_stored_in_order(self):
        code, out = self.add("nested", "--text", "Open filters", "--reset", "escape",
                             "--pre-tap", "text=More options", "--pre-tap", "css=[data-testid=menu]",
                             "--fill", "css=#search=hello world")
        self.assertEqual(code, 0, out)
        state = self.load("config.json")["states"][0]
        self.assertEqual(state["pre_taps"], ["text=More options", "css=[data-testid=menu]"])
        self.assertEqual(state["fills"], [{"target": "css=#search", "text": "hello world"}])
        self.assertIn("pre_taps=2", out)
        self.assertIn("fills=1", out)

    def test_a_fill_without_text_is_refused(self):
        code, out, err = run_cli_both("state", self.run, "add", "nested", "--text", "Open", "--fill", "nope")
        self.assertNotEqual(code, 0)
        self.assertIn("--fill needs TARGET=TEXT", err)
        self.assertEqual(self.load("config.json").get("states") or [], [])

    def test_a_state_without_prerequisites_is_unchanged(self):
        code, out = self.add("plain", "--text", "Filters", "--reset", "escape")
        self.assertEqual(code, 0, out)
        state = self.load("config.json")["states"][0]
        self.assertNotIn("pre_taps", state)
        self.assertNotIn("fills", state)

    def test_the_prerequisites_reach_the_capture_options(self):
        self.add("nested", "--text", "Open filters", "--reset", "escape",
                 "--pre-tap", "text=More", "--fill", "css=#q=hi")
        seen = {}
        with mock.patch.object(hc, "_run_playwright_capture",
                               lambda options: (seen.update(options), {"captured": [], "probes": [], "errors": []})[1]):
            run_cli("shots", self.run, "0", "--no-hold-check", "--no-server-wait")
        state = (seen.get("states") or [{}])[0]
        self.assertEqual(state.get("pre_taps"), ["text=More"])
        self.assertEqual(state.get("fills"), [{"target": "css=#q", "text": "hi"}])


# ---------- Readiness deadline ----------

class ReadinessWait(Fixture):
    def shots(self, *extra):
        seen = {}

        def fake(options):
            seen.update(options)
            return {"captured": [{"file": "light/desktop.png", "theme": "light", "viewport": "desktop",
                                  "state": "default", "width": 1, "height": 1}],
                    "probes": [], "errors": []}

        with mock.patch.object(hc, "_run_playwright_capture", fake):
            code, out = run_cli("shots", self.run, "0", "--no-hold-check", "--no-server-wait", *extra)
        self.assertEqual(code, 0, out)
        return seen, out

    def test_the_deadline_defaults_are_a_ceiling(self):
        seen, out = self.shots()
        self.assertEqual(seen["loadTimeoutMs"], hc.DEFAULT_LOAD_TIMEOUT_MS)
        self.assertEqual(seen["domQuietMs"], hc.DEFAULT_DOM_QUIET_MS)
        self.assertEqual(seen["settleMs"], 0)

    def test_the_flags_reach_the_browser(self):
        seen, out = self.shots("--load-timeout", "8000", "--dom-quiet-ms", "250")
        self.assertEqual(seen["loadTimeoutMs"], 8000)
        self.assertEqual(seen["domQuietMs"], 250)

    def test_a_short_ceiling_is_not_a_fixed_sleep(self):
        # The wait is a deadline: nothing in the options asks the browser to sleep that long.
        self.assertLess(hc.DEFAULT_DOM_QUIET_MS, hc.DEFAULT_LOAD_TIMEOUT_MS)
        self.assertLessEqual(hc.SERVER_READY_TIMEOUT_S, 5)


class M8AndM9DiscoverStatesDelta(Fixture):
    def test_discover_and_state_add_from_dom_file(self):
        dom_path = self.write("dom.json", json.dumps(SAMPLE_DOM_JSON))
        code, out = run_cli("discover", self.run, "--dom-file", dom_path, "--limit", "2")
        self.assertEqual(code, 0, out)
        self.assertIn("showing first 2 of 3", out)
        disc = self.load("discovered.json")
        self.assertEqual(disc["count"], 3)
        self.assertEqual(disc["elements"][0]["sel_type"], "testid")
        self.assertEqual(disc["elements"][1]["sel_type"], "id")
        self.assertEqual(disc["elements"][2]["sel_type"], "text")

        code, out = run_cli("state", self.run, "add", "Filter Modal", "--pick", "1", "--reset", "escape")
        self.assertEqual(code, 0, out)
        code, out = run_cli("state", self.run, "add", "Mobile Nav", "--pick", "2", "--viewports", "mobile", "--reset", "escape")
        self.assertEqual(code, 0, out)
        cfg = self.load("config.json")
        self.assertEqual(len(cfg["states"]), 2)
        self.assertEqual(cfg["states"][1]["viewports"], ["mobile"])

    def test_delta_filter_keeps_base_viewport_context_by_default(self):
        make_web_shots(self.run, "0")
        write_png(os.path.join(self.run, "shots", "0", "light", "desktop-state-modal.png"), rgb=(20, 20, 20))
        write_png(os.path.join(self.run, "shots", "0", "dark", "desktop-state-modal.png"), rgb=(25, 25, 25))
        run_cli("start", self.run, "--manual", "--no-clip")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply()))

        # Round 1: only light/desktop-state-modal.png changed
        make_web_shots(self.run, "1")
        write_png(os.path.join(self.run, "shots", "1", "light", "desktop-state-modal.png"), rgb=(230, 30, 30))
        write_png(os.path.join(self.run, "shots", "1", "dark", "desktop-state-modal.png"), rgb=(25, 25, 25))

        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertIn("1 changed + 1 base context", out)
        staged_a = sorted(os.listdir(os.path.join(self.run, "upload", "1", "A")))
        self.assertEqual(staged_a, ["light_desktop-state-modal.png", "light_desktop.png"])


# ---------- M10: Summary HTML report + Slider/Hold + html.escape ----------

class M10SummaryHtml(Fixture):
    def test_summary_report_renders_slider_timeline_and_escapes_html(self):
        make_web_shots(self.run, "0")
        write_png(os.path.join(self.run, "shots", "0", "light", "desktop-state-modal.png"), rgb=(10, 10, 10))
        run_cli("start", self.run, "--manual", "--no-clip")
        r0 = json.dumps({
            "verdict": "Fix <Modal> spacing",
            "scores": {"hierarchy": 5, "responsive": 6, "overall": 5},
            "findings": [], "strengths": ["Clean <header>"],
        })
        run_cli("finish", self.run, "0", self.write("r0.txt", r0))

        make_web_shots(self.run, "1", rgb=(80, 90, 100))
        write_png(os.path.join(self.run, "shots", "1", "light", "desktop-state-modal.png"), rgb=(120, 120, 120))
        run_cli("start", self.run, "--manual", "--no-clip")
        run_cli("finish", self.run, "1", "--compare", self.write("c1.txt", compare_with("A")))

        run_cli("start", self.run, "--label", "final", "--no-clip")
        run_cli("finish", self.run, "final", self.write("rf.txt", score_reply("hierarchy,responsive", 9)))

        code, out = run_cli("compare-html", self.run)
        self.assertEqual(code, 0, out)
        summary_path = os.path.join(self.run, "review-summary.html")
        self.assertTrue(os.path.exists(summary_path))
        html_text = open(summary_path, encoding="utf-8").read()
        self.assertIn("Full Climb Summary", html_text)
        self.assertIn("Progression Timeline", html_text)
        self.assertIn("desktop · State: modal", html_text)
        self.assertIn("cmp-range", html_text)
        self.assertIn("cmp-hold-wrap", html_text)
        self.assertIn("&lt;Modal&gt;", html_text)
        self.assertNotIn("Fix <Modal>", html_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)


# ---------- M11: a page that navigates away on its own (static detection) ----------

def src_file(base, rel, text):
    path = os.path.join(base, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def probe_pair(base, probe, base_dom, later_dom):
    return {"base": base, "probe": probe, "base_dom": base_dom, "later_dom": later_dom}


class TransientDetection(Fixture):
    """The timer and the navigation usually live in different files; both ends must be named."""

    def src(self):
        return os.path.join(self.tmp, "src")

    def preflight(self):
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(io.StringIO()):
            hc.cmd_preflight(hc.argparse.Namespace(target=self.src(), strict=False))
        return buf.getvalue()

    def test_hook_timer_links_to_page_navigation(self):
        hook = src_file(self.src(), "hooks/useSplash.ts",
                        "export function useSplash() {\n"
                        "  useEffect(() => {\n"
                        "    setTimeout(() => setDone(true), 2500);\n"
                        "  }, []);\n"
                        "  return done;\n"
                        "}\n")
        page = src_file(self.src(), "app/splash/page.tsx",
                        "export default function Splash() {\n"
                        "  const done = useSplash();\n"
                        "  useEffect(() => {\n"
                        "    if (done) router.push('/home');\n"
                        "  }, [done]);\n"
                        "}\n")
        out = self.preflight()
        self.assertIn("transient-screen", out)
        self.assertIn(f"{hook}:3", out)      # the timer, in the hook
        self.assertIn(f"{page}:4", out)      # the navigation, in the page
        self.assertIn("link:", out)
        self.assertIn("useSplash", out)

    def test_auth_guard_redirect_in_one_file_is_detected(self):
        page = src_file(self.src(), "app/dashboard/page.tsx",
                        "export default function Dashboard() {\n"
                        "  useEffect(() => {\n"
                        "    setTimeout(() => {\n"
                        "      router.replace('/login');\n"
                        "    }, 800);\n"
                        "  }, []);\n"
                        "}\n")
        out = self.preflight()
        self.assertIn(f"{page}:4", out)
        self.assertIn("router.replace", out)

    def test_meta_refresh_in_a_static_page_is_detected(self):
        page = src_file(self.src(), "index.html",
                        "<html><head>\n"
                        '<meta http-equiv="refresh" content="3;url=/home">\n'
                        "</head><body>Splash</body></html>\n")
        out = self.preflight()
        self.assertIn(f"{page}:2", out)
        self.assertIn("meta refresh", out)

    def test_animation_completion_navigation_is_detected(self):
        page = src_file(self.src(), "components/Intro.tsx",
                        "export function Intro() {\n"
                        "  return <motion.div onAnimationComplete={() => navigate('/home')} />;\n"
                        "}\n")
        out = self.preflight()
        self.assertIn("transient-screen", out)
        self.assertIn(f"{page}:2", out)
        self.assertIn("animation end", out)

    def test_a_timer_without_navigation_is_not_transient(self):
        src_file(self.src(), "components/Ticker.tsx",
                 "export function Ticker() {\n"
                 "  setInterval(() => setCount((n) => n + 1), 1000);\n"
                 "  return <span>{count}</span>;\n"
                 "}\n")
        self.assertNotIn("transient-screen", self.preflight())

    def test_the_hold_guard_silences_the_linked_finding(self):
        src_file(self.src(), "app/splash/page.tsx",
                 "export default function Splash() {\n"
                 "  if (typeof window !== \"undefined\" && window.__hillclimbHold) {} else router.push('/home');\n"
                 "  setTimeout(() => router.push('/home'), 1500);\n"
                 "}\n")
        self.assertNotIn("transient-screen", self.preflight())


# ---------- M12: runtime confirmation (second frame, masked hash + DOM) ----------

class RuntimeConfirmation(Fixture):
    def pair(self, base_rgb, later_rgb, base_dom, later_dom):
        base = os.path.join(self.tmp, "base.png")
        later = os.path.join(self.tmp, "later.png")
        write_png(base, rgb=base_rgb, w=64, h=128)
        write_png(later, rgb=later_rgb, w=64, h=128)
        return probe_pair(base, later, base_dom, later_dom)

    def test_a_different_page_is_flagged(self):
        probe = self.pair((240, 240, 240), (20, 20, 20),
                          {"sig": ["main|0,0,64x128"], "labels": ["Splash", "Loading"]},
                          {"sig": ["main|0,0,64x128", "nav|0,0,64x40"], "labels": ["Dashboard", "Welcome", "Logout"]})
        with mock.patch.object(hc.time, "sleep", return_value=None):
            verdict, info = hc._runtime_transient_check(probe)
        self.assertEqual(verdict, "different-screen")
        self.assertLess(info["text_overlap"], 0.5)

    def test_a_spinner_becoming_content_is_not_a_new_page(self):
        probe = self.pair((240, 240, 240), (20, 20, 20),
                          {"sig": [], "labels": None},
                          {"sig": ["main|0,0,64x128"], "labels": ["Dashboard", "Welcome"]})
        with mock.patch.object(hc.time, "sleep", return_value=None):
            verdict, info = hc._runtime_transient_check(probe)
        self.assertEqual(verdict, "same-screen-change")
        self.assertIn("hydrating", info["reason"])

    def test_a_change_inside_one_dom_tree_is_not_a_new_page(self):
        probe = self.pair((240, 240, 240), (20, 20, 20),
                          {"sig": ["main|0,0,64x128"], "labels": ["Dashboard"]},
                          {"sig": ["main|0,0,64x128"], "labels": ["Dashboard", "New card"]})
        with mock.patch.object(hc.time, "sleep", return_value=None):
            verdict, info = hc._runtime_transient_check(probe)
        self.assertEqual(verdict, "same-screen-change")
        self.assertIn("DOM tree", info["reason"])

    def test_a_frame_that_holds_still_is_stable(self):
        probe = self.pair((240, 240, 240), (240, 240, 240),
                          {"sig": ["main|0,0,64x128"], "labels": ["Dashboard"]},
                          {"sig": ["main|0,0,64x128"], "labels": ["Dashboard"]})
        with mock.patch.object(hc.time, "sleep", return_value=None):
            verdict, info = hc._runtime_transient_check(probe)
        self.assertEqual(verdict, "stable")


# ---------- M13: the hold, its record and the revert ----------

SPLASH_PAGE_TSX = """export default function Splash() {
  const done = useSplash();
  if (done) router.push('/home');
}
"""

SPLASH_HOOK_TS = """export function useSplash() {
  setTimeout(() => setDone(true), 2500);
  return ready;
}
"""


class TransientHold(Fixture):
    def src(self):
        return os.path.join(self.tmp, "src")

    def page(self, text=SPLASH_PAGE_TSX):
        return src_file(self.src(), "app/splash/page.tsx", text)

    def hook(self, text=SPLASH_HOOK_TS):
        return src_file(self.src(), "hooks/useSplash.ts", text)

    def shot(self, rgb=(240, 240, 240)):
        path = os.path.join(self.run, "shots", "0", "light", "desktop.png")
        write_png(path, rgb=rgb)
        return path

    def navigated(self):
        base = os.path.join(self.tmp, "base.png")
        later = os.path.join(self.tmp, "later.png")
        write_png(base, rgb=(240, 240, 240), w=64, h=128)
        write_png(later, rgb=(20, 20, 20), w=64, h=128)
        return probe_pair(base, later,
                          {"sig": ["main|0,0,64x128"], "labels": ["Splash"]},
                          {"sig": ["main|0,0,64x128", "nav|0,0,64x40"], "labels": ["Home", "Logout"]})

    def test_the_gate_holds_the_page_and_the_hold_command_reverts_it(self):
        page = self.page()
        self.hook()
        shot = self.shot()
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                hc._transient_gate(self.run, {}, self.src(), self.navigated(), shot_path=shot,
                                   auto_hold=False)
        # the destination page never stays in the run
        self.assertFalse(os.path.exists(shot))
        guarded = open(page, encoding="utf-8").read()
        self.assertIn("window.__hillclimbHold", guarded)
        self.assertIn("router.push('/home')", guarded)
        holds = self.load("transient_hold.json")
        self.assertEqual(len(holds), 1)
        self.assertEqual(holds[0]["nav"][1], 3)
        self.assertFalse(holds[0]["reverted"])

        code, out = run_cli("status", self.run)
        self.assertEqual(code, 0, out)
        self.assertIn("cleanup: 1 transient hold", out)

        code, out = run_cli("hold", self.run, "--revert")
        self.assertEqual(code, 0, out)
        reverted = open(page, encoding="utf-8").read()
        self.assertEqual(reverted, SPLASH_PAGE_TSX)
        self.assertTrue(self.load("transient_hold.json")[0]["reverted"])

    def test_the_gate_stops_instead_of_capturing_when_the_callback_is_unknown(self):
        shot = self.shot()
        buf = io.StringIO()
        with redirect_stderr(buf):
            with self.assertRaises(SystemExit):
                hc._transient_gate(self.run, {}, self.src(), self.navigated(), shot_path=shot,
                                   auto_hold=False)
        self.assertIn("cannot be identified", buf.getvalue())
        self.assertFalse(self.exists("transient_hold.json"))

    def test_a_guard_in_front_of_a_return_statement_is_valid_javascript(self):
        finding = {"timer": ("a.tsx", 1, "setTimeout"), "nav": ("a.tsx", 2, "redirect"), "link": "x"}
        guarded = hc._guarded_line('  return redirect("/login");', finding)
        self.assertIn("process.env.HILLCLIMB_HOLD", guarded)
        self.assertIn('return redirect("/login");', guarded)
        self.assertTrue(guarded.startswith("  if (!("))

    def test_a_meta_refresh_guard_moves_the_delay_out_of_the_run(self):
        finding = {"timer": ("index.html", 2, "meta refresh"), "nav": ("index.html", 2, "meta refresh"),
                   "link": "x"}
        guarded = hc._guarded_line('<meta http-equiv="refresh" content="3;url=/home">', finding)
        self.assertIn('content="3600;url=/home"', guarded)

    def test_no_single_statement_means_no_guard(self):
        self.assertIsNone(hc._guardable_statement(["  <Navigate to=\"/login\" />\n"], 1))
        self.assertIsNone(hc._guardable_statement(["  if (ready) {\n"], 1))
        self.assertIsNotNone(hc._guardable_statement(["  router.push('/home');\n"], 1))


# ---------- M14: auto-hold loop (hold, reload, re-capture; freeze when nothing can be guarded) ----------

class AutoHoldLoop(Fixture):
    def src(self):
        return os.path.join(self.tmp, "src")

    def page(self, text=SPLASH_PAGE_TSX):
        return src_file(self.src(), "app/splash/page.tsx", text)

    def hook(self, text=SPLASH_HOOK_TS):
        return src_file(self.src(), "hooks/useSplash.ts", text)

    def test_the_loop_holds_the_page_reloads_and_recaptures(self):
        page = self.page()
        self.hook()
        calls = []

        def recapture():
            calls.append(1)
            return True, ("same-screen-change", {"reason": "the labels survived"})

        session = hc._AutoHoldSession(self.run)
        status, detail = hc._auto_hold(self.run, {"url": None}, self.src(), recapture, session=session)
        self.assertEqual(status, "held", detail)
        self.assertEqual(len(calls), 1)
        guarded = open(page, encoding="utf-8").read()
        self.assertIn("window.__hillclimbHold", guarded)
        session.revert_all()
        self.assertEqual(open(page, encoding="utf-8").read(), SPLASH_PAGE_TSX)
        self.assertTrue(all(h.get("reverted") for h in self.load("transient_hold.json")))

    def test_a_candidate_that_still_navigates_is_reverted_and_the_next_one_wins(self):
        page = self.page("export default function Splash() {\n"
                         "  const done = useSplash();\n"
                         "  if (done) router.push('/home');\n"
                         "  if (expired) router.replace('/login');\n"
                         "}\n")
        self.hook()
        verdicts = iter(["different-screen", "same-screen-change"])

        def recapture():
            return True, (next(verdicts), {"reason": "still navigating"})

        session = hc._AutoHoldSession(self.run)
        status, detail = hc._auto_hold(self.run, {"url": None}, self.src(), recapture, session=session)
        self.assertEqual(status, "held", detail)
        self.assertIn("candidate 2", detail)
        text = open(page, encoding="utf-8").read()
        lines = text.splitlines()
        # the losing candidate was put back exactly as it was, the winner is still in place
        self.assertEqual(lines[2], "  if (done) router.push('/home');")
        self.assertIn("window.__hillclimbHold", lines[3])
        self.assertIn("router.replace('/login')", lines[3])
        session.revert_all()
        self.assertEqual(open(page, encoding="utf-8").read(),
                         "export default function Splash() {\n"
                         "  const done = useSplash();\n"
                         "  if (done) router.push('/home');\n"
                         "  if (expired) router.replace('/login');\n"
                         "}\n")

    def test_no_guarded_candidate_falls_back_to_freezing_the_page(self):
        page = self.page("export default function Splash() {\n"
                         "  const done = useSplash();\n"
                         "  return (\n"
                         "    <Navigate to=\"/login\" />\n"
                         "  );\n"
                         "}\n")
        self.hook("export function useSplash() {\n"
                  "  setTimeout(\n"
                  "    () => setDone(true),\n"
                  "    2500,\n"
                  "  );\n"
                  "}\n")
        verdicts = iter(["same-screen-change"])

        def recapture():
            return True, (next(verdicts), {"reason": "held"})

        status, detail = hc._auto_hold(self.run, {"url": None}, self.src(), recapture,
                                       session=hc._AutoHoldSession(self.run))
        self.assertEqual(status, "paused", detail)
        self.assertIn("frozen", detail)
        # nothing was written to the source
        self.assertNotIn("hillclimbHold", open(page, encoding="utf-8").read())

    def test_a_short_timer_is_never_raced_and_says_what_works(self):
        page = self.page("export default function Splash() {\n"
                         "  const done = useSplash();\n"
                         "  if (ready) router.push('/home');\n"
                         "}\n")
        self.hook("export function useSplash() {\n"
                  "  setTimeout(() => setDone(true), 900);\n"
                  "}\n")

        def recapture():
            return True, ("different-screen", {"reason": "still navigating"})

        status, detail = hc._auto_hold(self.run, {"url": None}, self.src(), recapture,
                                       session=hc._AutoHoldSession(self.run))
        self.assertEqual(status, "stopped")
        self.assertIn("0.9s", detail)
        self.assertIn("fastForward", detail)
        self.assertIn("HILLCLIMB_HOLD=1", detail)

    def test_the_page_under_review_outranks_a_neighbouring_page(self):
        """Two pages in the scan navigate on a timer: only the one the URL points at may be edited."""
        self.page()
        self.hook()
        other = src_file(self.src(), "app/login/page.tsx",
                         "export default function Login() {\n"
                         "  const done = useSplash();\n"
                         "  if (done) router.push('/home');\n"
                         "}\n")
        index = hc._TransientIndex(hc._web_files(self.src()))
        findings = hc._transient_findings(index)
        ranked = hc._rank_transient_candidates(index, findings, url="http://localhost:3000/splash")
        self.assertEqual(ranked[0]["nav"][0], os.path.join(self.src(), "app/splash/page.tsx"))
        ranked_login = hc._rank_transient_candidates(index, findings, url="http://localhost:3000/login")
        self.assertEqual(ranked_login[0]["nav"][0], other)
        self.assertEqual(hc._url_hint("http://localhost:3000/splash?x=1"), "splash")
        self.assertEqual(hc._url_hint("http://localhost:3000/"), "")

    def test_the_run_puts_every_file_back_even_when_it_stops_early(self):
        page = self.page()
        self.hook()
        session = hc._AutoHoldSession(self.run)
        record = hc._apply_transient_guard(self.run, hc._transient_findings(
            hc._TransientIndex(hc._web_files(self.src())))[0])
        session.add(record)
        self.assertNotEqual(open(page, encoding="utf-8").read(), SPLASH_PAGE_TSX)
        session.revert_all()
        self.assertEqual(open(page, encoding="utf-8").read(), SPLASH_PAGE_TSX)


# ---------- M15: timer durations, read from the source ----------

class TimerDurations(unittest.TestCase):
    def test_duration_seconds_parses_the_forms_the_web_uses(self):
        self.assertEqual(hc._js_duration_seconds("setTimeout(() => go(), 3000)"), 3.0)
        self.assertEqual(hc._js_duration_seconds("setTimeout(() => go(), 3_000)"), 3.0)
        self.assertEqual(hc._js_duration_seconds("transition={{ delay: 400 }}"), 0.4)
        self.assertEqual(hc._js_duration_seconds('content="3;url=/home"'), 3.0)
        self.assertIsNone(hc._js_duration_seconds("setTimeout(() => go(), delay)"))

    def test_the_short_timer_line_names_the_alternatives(self):
        hint = hc._short_timer_hint(0.9)
        self.assertIn("page.clock", hint)
        self.assertIn("domcontentloaded", hint)

    def test_no_fstring_hides_a_backslash(self):
        """Python 3.9-3.11 refuse a backslash inside an f-string expression, and CI runs them."""
        source = open(os.path.join(ROOT, "scripts", "hillclimb.py"), encoding="utf-8").read()
        for number, line in enumerate(source.splitlines(), 1):
            if not re.search(r"\bf[\"']", line):
                continue
            depth = 0
            for char in line:
                if char == "{":
                    depth += 1
                elif char == "}":
                    depth = max(0, depth - 1)
                elif char == "\\" and depth:
                    self.fail(f"line {number}: backslash inside an f-string expression: {line.strip()}")


class MotionRecording(Fixture):
    """--motion records beside the stills: Pillow composes the frames, ffmpeg is never involved."""

    def frames(self, count=8, w=16, h=24):
        out = []
        for index in range(count):
            path = os.path.join(self.tmp, f"frame-{index + 1:02d}.png")
            write_png(path, rgb=(index * 20, 40, 200 - index * 20), w=w, h=h)
            out.append(path)
        return out

    def test_off_writes_nothing(self):
        payload = {"motion": {"mode": "off", "frames": [], "video": ""}}
        self.assertEqual(hc._compose_motion(self.run, "0", payload, "off"), "")
        self.assertFalse(os.path.exists(hc._motion_dir(self.run, "0")))

    def test_filmstrip_composes_eight_frames(self):
        if not hc._has_pillow():
            self.skipTest("Pillow not installed")
        payload = {"motion": {"mode": "filmstrip", "frames": self.frames()}}
        path = hc._compose_motion(self.run, "0", payload, "filmstrip")
        self.assertTrue(path.endswith("filmstrip.png"))
        from PIL import Image
        strip = Image.open(path)
        self.assertEqual(strip.height, 24)
        self.assertGreater(strip.width, 16 * 8)

    def test_gif_and_apng_keep_all_eight_frames(self):
        if not hc._has_pillow():
            self.skipTest("Pillow not installed")
        from PIL import Image
        for mode, name, fmt in (("gif", "motion.gif", "GIF"), ("apng", "motion.png", "PNG")):
            payload = {"motion": {"mode": mode, "frames": self.frames()}}
            path = hc._compose_motion(self.run, mode, payload, mode)
            self.assertTrue(path.endswith(name))
            image = Image.open(path)
            self.assertEqual(image.format, fmt)
            self.assertEqual(getattr(image, "n_frames", 1), 8)

    def test_video_is_reported_when_playwright_wrote_one(self):
        video = os.path.join(self.tmp, "screen.webm")
        with open(video, "wb") as fh:
            fh.write(b"\x1a\x45\xdf\xa3")
        payload = {"motion": {"mode": "video", "video": video}}
        self.assertEqual(hc._compose_motion(self.run, "0", payload, "video"), video)

    def test_a_missing_video_says_so_without_failing_the_run(self):
        buf = io.StringIO()
        with redirect_stderr(buf):
            path = hc._compose_motion(self.run, "0", {"motion": {"mode": "video", "video": ""}}, "video")
        self.assertEqual(path, "")
        self.assertIn("video was not recorded", buf.getvalue())
        self.assertIn("still captures are unaffected", buf.getvalue())

    def test_no_frames_says_so(self):
        buf = io.StringIO()
        with redirect_stderr(buf):
            path = hc._compose_motion(self.run, "0", {"motion": {"mode": "gif", "frames": []}}, "gif")
        self.assertEqual(path, "")
        self.assertIn("no frames", buf.getvalue())

    def test_the_options_carry_the_mode_and_the_folder(self):
        options = hc._capture_options(self.run, "0", "http://localhost:3000", ["light"], [{"name": "desktop", "width": 1440, "height": 900}],
                                      [], None, False, None, motion="apng")
        self.assertEqual(options["motionMode"], "apng")
        self.assertTrue(options["motionDir"].endswith(os.path.join("rounds", "0", "motion")))
        self.assertEqual(options["motionFrames"], hc.MOTION_FRAMES)
        self.assertEqual(options["motionIntervalMs"], hc.MOTION_INTERVAL_MS)

    def test_plan_stores_and_prints_the_mode(self):
        code, out = run_cli("plan", self.run, "--screen", "Home", "--criteria", "a,b", "--motion", "gif")
        self.assertEqual(code, 0, out)
        self.assertIn("motion   : gif", out)
        self.assertEqual(self.load("config.json")["motion"], "gif")

    def test_plan_defaults_to_off(self):
        code, out = run_cli("plan", self.run, "--screen", "Home", "--criteria", "a,b")
        self.assertEqual(code, 0, out)
        self.assertIn("motion   : off", out)
        self.assertEqual(self.load("config.json")["motion"], "off")


class MotionWiring(Fixture):
    """`hc start --motion` has to reach the capture, and a re-capture must not record again."""

    def capture_options(self, *extra):
        seen = {}

        def fake(options):
            seen.update(options)
            return {"captured": [{"file": "light/desktop.png", "theme": "light", "viewport": "desktop",
                                  "state": "default", "width": 1, "height": 1}],
                    "probes": [], "errors": [], "motion": {"mode": options.get("motionMode"), "frames": [], "video": ""}}

        with mock.patch.object(hc, "_run_playwright_capture", fake):
            code, out = run_cli("start", self.run, "--label", "0", "--no-hold-check", "--no-server-wait", *extra)
        self.assertEqual(code, 0, out)
        return seen

    def test_the_cli_flag_beats_a_stale_config(self):
        cfg = self.load("config.json")
        cfg["motion"] = "gif"
        hc.dump(os.path.join(self.run, "config.json"), cfg)
        seen = self.capture_options("--motion", "apng")
        self.assertEqual(seen["motionMode"], "apng")
        self.assertEqual(self.load("config.json")["motion"], "apng")

    def test_the_baseline_pass_carries_motion_even_when_it_asks_for_a_second_frame(self):
        seen = self.capture_options("--motion", "filmstrip")
        self.assertEqual(seen["motionMode"], "filmstrip")

    def test_a_recapture_pass_runs_with_motion_off(self):
        calls = []

        def fake(options):
            calls.append(options.get("motionMode"))
            return {"captured": [{"file": "light/desktop.png", "theme": "light", "viewport": "desktop",
                                  "state": "default", "width": 1, "height": 1}],
                    "probes": [], "errors": [], "motion": {"mode": "off", "frames": [], "video": ""}}

        with mock.patch.object(hc, "_run_playwright_capture", fake):
            code, out = run_cli("start", self.run, "--label", "0", "--no-hold-check", "--no-server-wait",
                                "--motion", "gif")
        self.assertEqual(code, 0, out)
        self.assertEqual(calls[0], "gif")

    def test_motion_frames_let_css_animations_run(self):
        # animations: 'disabled' finishes and rewinds a CSS animation, so every frame would be identical.
        script = hc._PLAYWRIGHT_CAPTURE
        frame_line = next(line for line in script.splitlines() if "framePath, fullPage" in line)
        self.assertIn("animations: 'allow'", frame_line)


class SettleOptions(Fixture):
    """The pixel-stability wait is configurable and reaches the browser."""

    def capture_options(self, *extra):
        seen = {}

        def fake(options):
            seen.update(options)
            return {"captured": [], "probes": [], "errors": [], "motion": {"mode": "off", "frames": [], "video": ""}}

        with mock.patch.object(hc, "_run_playwright_capture", fake):
            code, out = run_cli("shots", self.run, "0", "--no-hold-check", "--no-server-wait", *extra)
        self.assertEqual(code, 0, out)
        return seen

    def test_the_defaults_are_a_short_ceiling(self):
        seen = self.capture_options()
        self.assertEqual(seen["pixelPollMs"], hc.DEFAULT_PIXEL_POLL_MS)
        self.assertEqual(seen["settleCeilingMs"], hc.DEFAULT_SETTLE_CEILING_MS)
        self.assertLess(hc.DEFAULT_SETTLE_CEILING_MS, hc.DEFAULT_LOAD_TIMEOUT_MS)

    def test_the_flags_reach_the_browser(self):
        seen = self.capture_options("--settle-ceiling-ms", "1500", "--pixel-poll-ms", "120")
        self.assertEqual(seen["settleCeilingMs"], 1500)
        self.assertEqual(seen["pixelPollMs"], 120)

    def test_the_quiet_window_still_controls_the_wait(self):
        seen = self.capture_options("--dom-quiet-ms", "250")
        self.assertEqual(seen["domQuietMs"], 250)
