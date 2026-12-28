#!/usr/bin/env python3
"""Tests for wp (web_pilot.py). No browser and no dev server needed.

Run:  python3 -m unittest discover -s test      (from the skill folder)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "web_pilot.py")
FAKE = os.path.join(HERE, "fake_bridge.py")
FIX = os.path.join(HERE, "fixtures")
APP = os.path.join(FIX, "app.json")

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import web_pilot as wp  # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class Run:
    """Runs the real script as a subprocess against the fake bridge."""

    def __init__(self, page=APP):
        self.tmp = tempfile.mkdtemp(prefix="wp-test-")
        self.log_path = os.path.join(self.tmp, "log.jsonl")
        self.app = os.path.join(self.tmp, "app")
        os.makedirs(self.app, exist_ok=True)
        with open(os.path.join(self.app, "package.json"), "w", encoding="utf-8") as f:
            f.write('{"scripts": {"dev": "vite", "build": "vite build"}}')
        self.env = dict(os.environ)
        self.env.update({
            "WP_BRIDGE": "%s %s" % (sys.executable, FAKE),
            "WP_STATE": os.path.join(self.tmp, "state.json"),
            "FAKE_PAGE": page,
            "FAKE_LOG": self.log_path,
        })
        for k in ("FAKE_ERROR",):
            self.env.pop(k, None)
        self.call("use", "http://app.test")
        self.call("setup", self.app, "--dev", "npm run dev", "--url", "http://app.test")

    def call(self, *args, **env):
        e = dict(self.env)
        e.update(env)
        p = subprocess.run([sys.executable, SCRIPT] + list(args), env=e,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=90)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def log(self):
        if not os.path.exists(self.log_path):
            return []
        return [json.loads(line) for line in read(self.log_path).splitlines() if line]

    def clear_log(self):
        if os.path.exists(self.log_path):
            os.remove(self.log_path)

    def close(self):
        self.call("stop")
        shutil.rmtree(self.tmp, ignore_errors=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.r = Run()

    def tearDown(self):
        self.r.close()

    def ok(self, *args, **env):
        code, out, err = self.r.call(*args, **env)
        self.assertEqual(code, 0, "exit %s\nout:%s\nerr:%s" % (code, out, err))
        self.assertEqual(err, "")
        return out

    def bad(self, *args, code=2, **env):
        got, out, err = self.r.call(*args, **env)
        self.assertEqual(got, code, "out:%s err:%s" % (out, err))
        self.assertTrue(err.startswith("err: "), err)
        return err


class TestCli(Base):
    def test_help_lists_the_loop(self):
        code, out, _ = self.r.call("--help")
        self.assertEqual(code, 0)
        for word in ("wp snap", "wp click", "wp run", "wp test", "Exit codes"):
            self.assertIn(word, out)

    def test_version(self):
        self.assertIn("wp 0.1.0", self.ok("--version"))

    def test_unknown_command(self):
        self.assertIn("unknown command", self.bad("wobble"))

    def test_unknown_flag(self):
        self.assertIn("unknown flag", self.bad("snap", "--nope"))

    def test_no_app_selected(self):
        env = {"WP_STATE": os.path.join(self.r.tmp, "empty.json")}
        self.assertIn("no app selected", self.bad("snap", **env))

    def test_use_remembers_the_url(self):
        out = self.ok("use", "app.test")
        self.assertIn("tgt=http://app.test", out)


class TestSetup(Base):
    def test_asks_instead_of_guessing(self):
        code, out, err = self.r.call("setup", self.r.app)
        self.assertEqual(code, 3)
        self.assertIn("npm run dev", out)
        self.assertIn("question 1", out)
        self.assertIn("question 2", out)
        self.assertIn("setup needs", err)

    def test_stores_both_answers(self):
        out = self.ok("setup", self.r.app, "--dev", "npm run dev",
                      "--url", "http://localhost:5173")
        self.assertIn("ok url=http://localhost:5173", out)
        self.assertIn("ok dev=npm run dev", out)
        self.assertIn("playwright:", out)

    def test_dry_run_writes_nothing(self):
        state = os.path.join(self.r.tmp, "dry.json")
        out = self.ok("setup", self.r.app, "--dev", "npm run dev",
                      "--url", "http://localhost:5173", "--dry-run",
                      WP_STATE=state)
        self.assertIn("would store", out)
        self.assertFalse(os.path.exists(state))

    def test_static_page_candidate(self):
        with open(os.path.join(self.r.app, "index.html"), "w") as f:
            f.write("<h1>hi</h1>")
        os.remove(os.path.join(self.r.app, "package.json"))
        code, out, _ = self.r.call("setup", self.r.app)
        self.assertEqual(code, 3)
        self.assertIn("npx serve .", out)


class TestSnap(Base):
    def test_lines_fold_state_and_bounds(self):
        out = self.ok("snap")
        self.assertTrue(out.startswith("snap 8/8 @/\n"), out)
        self.assertIn('#1 h1 "Sign in"', out)
        self.assertIn('#2 input type=email "Email" id=email', out)
        self.assertIn('#4 button "Sign in" testid=submit', out)
        self.assertIn(" off", out.split("Delete account")[1].split("\n")[0])
        self.assertIn(" out", out.split("Old banner")[1].split("\n")[0])
        self.assertNotIn("@16,64", out)

    def test_bounds_flag_puts_them_back(self):
        out = self.ok("snap", "--bounds")
        self.assertIn("@16,64,240x32", out)

    def test_snap_twice_is_identical(self):
        self.ok("snap")
        self.assertEqual(self.ok("snap"), self.ok("snap"))

    def test_path_shows_only_when_it_changes(self):
        self.ok("snap")
        out = self.ok("open", "/settings")
        self.assertIn("ok open /settings", out)
        self.assertIn("full 3", out)
        out = self.ok("snap")
        self.assertTrue(out.startswith("snap 3/3\n"), out)

    def test_raw_is_the_collected_listing(self):
        out = self.ok("snap", "--raw")
        doc = json.loads(out)
        self.assertEqual(len(doc), 8)
        self.assertEqual(doc[1]["id"], "email")

    def test_snap_is_smaller_than_the_raw_listing(self):
        raw = self.ok("snap", "--raw")
        self.r.clear_log()
        small = self.ok("snap")
        self.assertLess(len(small), len(raw) / 3)


class TestRefs(Base):
    def test_a_ref_keeps_its_number_while_the_element_exists(self):
        self.ok("snap")
        first = self.ok("snap")
        second = self.ok("snap")
        self.assertEqual(first, second)

    def test_new_elements_get_new_numbers_and_old_ones_are_never_reused(self):
        self.ok("snap")
        out = self.ok("click", "#4")
        self.assertIn('#9 h1 "Welcome"', out)
        self.assertNotIn("#1 ", out)

    def test_a_screen_that_comes_back_keeps_its_numbers(self):
        before = self.ok("snap")
        self.ok("open", "/settings")
        back = self.ok("open", "/")
        self.assertIn("#1 h1 \"Sign in\"", back)
        self.assertEqual(before.splitlines()[1], back.splitlines()[2])

    def test_unknown_ref_is_an_error(self):
        self.ok("snap")
        self.assertIn("no ref #99", self.bad("click", "#99"))

    def test_not_a_ref(self):
        self.assertIn("not a ref", self.bad("click", "save"))


class TestDelta(Base):
    def test_click_prints_the_change(self):
        self.ok("open", "/settings")
        out = self.ok("click", "#2")
        self.assertIn("ok #2 testid=save", out)
        self.assertIn('"Saved"', out)

    def test_nothing_changed_is_one_equals(self):
        self.ok("snap")
        out = self.ok("click", "--testid", "del")
        self.assertTrue(out.endswith("ok testid=del\n=\n"), out)

    def test_a_navigation_prints_the_new_screen(self):
        self.ok("snap")
        out = self.ok("open", "/welcome")
        self.assertIn("full 4", out)
        self.assertIn('h1 "Welcome"', out)

    def test_a_changed_row_keeps_its_type_and_key(self):
        self.ok("snap")
        self.ok("type", "#2", "a@b.io")
        out = self.ok("type", "#2", "c@d.io")
        line = [l for l in out.splitlines() if l.startswith("~")][0]
        self.assertEqual(line.count("id=email"), 1)
        self.assertIn('value="c@d.io"', line)


class TestActions(Base):
    def test_type_replaces_the_value(self):
        self.ok("snap")
        out = self.ok("type", "#2", "a@b.io")
        self.assertIn('value="a@b.io"', out)

    def test_type_submit(self):
        self.ok("snap")
        out = self.ok("type", "#2", "a@b.io", "--submit")
        self.assertIn("+enter", out)

    def test_type_refuses_a_heading(self):
        self.ok("snap")
        self.assertIn("not a field", self.bad("type", "#1", "x"))

    def test_click_with_a_selector_needs_no_snapshot(self):
        out = self.ok("click", "--testid", "submit")
        self.assertIn("ok testid=submit", out)
        self.assertIn("You are in", out)

    def test_two_same_names_fall_back_to_the_centre(self):
        self.ok("open", "/board")
        out = self.ok("click", "--role", "button", "--name", "Remove")
        self.assertIn("ok role=button", out)

    def test_key_and_scroll_and_shot(self):
        self.assertIn("ok key enter", self.ok("key", "enter"))
        self.assertIn("ok scroll down 300", self.ok("scroll", "down", "300"))
        out = self.ok("shot", os.path.join(self.r.tmp, "s.png"))
        self.assertIn("shot ", out)
        self.assertIn("1280x800", out)

    def test_wait_for_words(self):
        self.assertIn('ok wait "Sign in"', self.ok("wait", "Sign in"))

    def test_wait_times_out_with_one_line(self):
        err = self.bad("wait", "Nothing here", code=1)
        self.assertIn("timed out", err)

    def test_open_a_path_keeps_the_host(self):
        out = self.ok("open", "/settings")
        self.assertIn("/settings", out)

    def test_open_an_unknown_path_fails(self):
        self.assertIn("ERR_FILE_NOT_FOUND", self.bad("open", "/nope", code=1))


class TestFindState(Base):
    def test_find_matches_lines(self):
        self.ok("snap")
        out = self.ok("find", "sign in")
        self.assertIn("button", out)
        self.assertEqual(self.ok("find", "zzz"), "none\n")

    def test_state_shows_the_target(self):
        self.ok("snap")
        out = self.ok("state")
        self.assertIn("tgt=http://app.test", out)
        self.assertIn("refs=8", out)
        self.assertIn("browser=127.0.0.1:", out)

    def test_state_check_counts_the_change(self):
        self.ok("snap")
        self.ok("open", "/settings")
        self.assertIn("changed=", self.ok("state", "--check"))

    def test_stop_closes_the_browser(self):
        self.ok("snap")
        self.assertIn("browser stopped", self.ok("stop"))
        self.assertIn("no browser was running", self.ok("stop"))


class TestRun(Base):
    def test_two_steps_one_diff(self):
        self.ok("snap")
        out = self.ok("run", "click #4; click --testid open")
        self.assertIn("ok 2 steps", out)
        self.assertIn("Settings", out)

    def test_steps_as_separate_arguments(self):
        self.ok("snap")
        out = self.ok("run", "click #4", "click --testid open")
        self.assertIn("ok 2 steps", out)

    def test_unknown_step(self):
        self.assertIn("unknown step", self.bad("run", "wobble #1"))

    def test_a_dead_step_stops_the_run(self):
        self.ok("snap")
        code, out, err = self.r.call("run", "click #1; click #4")
        self.assertEqual(code, 1)
        self.assertIn("! step 1 (click) changed nothing", out)
        self.assertIn("stopped at step 1", err)

    def test_snap_inside_a_run(self):
        self.ok("snap")
        out = self.ok("run", "click #4; snap; click --testid open")
        self.assertIn("ok 2 steps", out)

    def test_no_verify_lets_a_dead_step_pass(self):
        self.ok("snap")
        out = self.ok("run", "click #1; click #4", "--no-verify")
        self.assertIn("ok 2 steps", out)


class TestRecord(Base):
    def test_record_needs_a_name(self):
        self.assertIn("record needs a name", self.bad("test", "record"))

    def test_record_act_stop_saves_a_flow(self):
        self.ok("test", "record", "login", "--success", "You are in")
        self.ok("snap")
        self.ok("type", "#2", "a@b.io")
        self.ok("click", "#4")
        out = self.ok("test", "stop")
        self.assertIn("saved login: 2 steps", out)
        path = os.path.join(self.r.tmp, "flows", "login.json")
        flow = json.loads(read(path))
        self.assertEqual(len(flow["steps"]), 2)
        self.assertEqual(flow["success"], "You are in")
        self.assertEqual(flow["steps"][1]["selector"], {"testid": "submit"})
        self.assertNotIn("ref", json.dumps(flow))

    def test_stop_without_actions_is_an_error(self):
        self.ok("test", "record", "empty")
        self.assertIn("nothing was recorded", self.bad("test", "stop"))

    def test_stop_without_success_warns(self):
        self.ok("test", "record", "nosuccess")
        self.ok("click", "--testid", "submit")
        out = self.ok("test", "stop")
        self.assertIn("! no --success", out)

    def test_list_shows_flows(self):
        self.ok("test", "record", "login", "--success", "You are in")
        self.ok("click", "--testid", "submit")
        self.ok("test", "stop")
        out = self.ok("test", "list")
        self.assertIn("login 1 steps", out)


class TestGen(Base):
    def record_login(self):
        self.ok("test", "record", "login", "--success", "You are in")
        self.ok("snap")
        self.ok("type", "#2", "a@b.io")
        self.ok("click", "#4")
        self.ok("test", "stop")

    def test_generated_test_is_playwright(self):
        self.record_login()
        out = self.ok("test", "gen", "login")
        self.assertIn("wrote tests/login.spec.ts", out)
        text = read(os.path.join(self.r.app, "tests", "login.spec.ts"))
        self.assertIn("import { test, expect } from '@playwright/test';", text)
        self.assertIn("await page.getByTestId('submit').click();", text)
        self.assertIn("await expect(page.getByText('You are in')).toBeVisible();", text)
        self.assertEqual(text.count("page.goto"), 1)

    def test_field_by_id_uses_a_locator(self):
        self.record_login()
        self.ok("test", "gen", "login")
        text = read(os.path.join(self.r.app, "tests", "login.spec.ts"))
        self.assertIn("await page.locator('#email').fill('a@b.io');", text)

    def test_js_flag_writes_a_js_file(self):
        self.record_login()
        self.ok("test", "gen", "login", "--js")
        self.assertTrue(os.path.exists(os.path.join(self.r.app, "tests", "login.spec.js")))

    def test_an_existing_file_is_not_overwritten(self):
        self.record_login()
        self.ok("test", "gen", "login")
        self.assertIn("exists; pass --force", self.bad("test", "gen", "login"))
        self.assertIn("wrote", self.ok("test", "gen", "login", "--force"))

    def test_dry_run_prints_and_writes_nothing(self):
        self.record_login()
        out = self.ok("test", "gen", "login", "--dry-run")
        self.assertIn("test('login'", out)
        self.assertFalse(os.path.exists(os.path.join(self.r.app, "tests")))

    def test_no_flow_is_an_error(self):
        self.assertIn("no recorded flow", self.bad("test", "gen", "ghost"))

    def test_a_point_click_becomes_a_todo(self):
        self.ok("test", "record", "board", "--success", "Board")
        self.ok("open", "/board")
        snap = self.ok("snap")
        ref = [l.split()[0] for l in snap.splitlines() if '"Edit"' in l][0]
        self.ok("click", ref)
        self.ok("test", "stop")
        out = self.ok("test", "gen", "board")
        self.assertIn("became a TODO", out)
        text = read(os.path.join(self.r.app, "tests", "board.spec.ts"))
        self.assertIn("// TODO", text)


class TestInit(Base):
    def test_needs_a_url(self):
        env = {"WP_STATE": os.path.join(self.r.tmp, "fresh.json")}
        code, out, err = self.r.call("test", "init", self.r.app, **env)
        self.assertEqual(code, 3)
        self.assertIn("ask the user", out)

    def test_writes_the_harness_once(self):
        out = self.ok("test", "init", self.r.app)
        self.assertIn("tests: added", out)
        self.assertIn("playwright.config.ts: added", out)
        self.assertIn(".gitignore: added", out)
        self.assertTrue(os.path.isdir(os.path.join(self.r.app, "tests")))
        cfg = read(os.path.join(self.r.app, "playwright.config.ts"))
        self.assertIn("baseURL: 'http://app.test'", cfg)
        self.assertIn(".web-pilot/", read(os.path.join(self.r.app, ".gitignore")))

    def test_second_run_changes_nothing(self):
        self.ok("test", "init", self.r.app)
        out = self.ok("test", "init", self.r.app)
        self.assertIn("nothing to change", out)
        self.assertNotIn("added", out)

    def test_an_existing_config_is_left_alone(self):
        path = os.path.join(self.r.app, "playwright.config.ts")
        with open(path, "w", encoding="utf-8") as f:
            f.write("// mine\n")
        out = self.ok("test", "init", self.r.app)
        self.assertIn("playwright.config.ts: ok", out)
        self.assertEqual(read(path), "// mine\n")

    def test_dry_run_writes_nothing(self):
        out = self.ok("test", "init", self.r.app, "--dry-run")
        self.assertIn("added", out)
        self.assertFalse(os.path.exists(os.path.join(self.r.app, "tests")))
        self.assertFalse(os.path.exists(os.path.join(self.r.app, ".gitignore")))


class TestReplay(Base):
    def flow(self, success="You are in"):
        self.ok("test", "record", "login", "--success", success)
        self.ok("snap")
        self.ok("click", "#4")
        self.ok("test", "stop")

    def test_replay_passes(self):
        self.flow()
        out = self.ok("test", "replay", "login")
        self.assertIn("pass login", out)

    def test_replay_fails_on_the_end_state(self):
        self.flow(success="Not on this page")
        code, out, err = self.r.call("test", "replay", "login")
        self.assertEqual(code, 1)
        self.assertIn("is not on screen at the end", out)

    def test_replay_without_success_says_so(self):
        self.ok("test", "record", "login")
        self.ok("click", "--testid", "submit")
        self.ok("test", "stop")
        out = self.ok("test", "replay", "login")
        self.assertIn("! no --success", out)


class TestFailures(Base):
    def test_bridge_error_is_one_line(self):
        err = self.bad("snap", code=1, FAKE_ERROR="net::ERR_CONNECTION_REFUSED")
        self.assertIn("ERR_CONNECTION_REFUSED", err)
        self.assertEqual(len(err.strip().splitlines()), 1)

    def test_a_missing_bridge_names_node(self):
        err = self.bad("snap", code=1, WP_BRIDGE="/nonexistent/bridge")
        self.assertIn("bridge not found", err)


class TestUnits(unittest.TestCase):
    def test_sig_prefers_testid_then_id(self):
        self.assertEqual(wp.sig_of({"testid": "a", "id": "b"}), "t:a")
        self.assertEqual(wp.sig_of({"id": "b"}), "i:b")
        self.assertEqual(wp.sig_of({"role": "button", "name": "Go"}), "control|button||Go")

    def test_refs_are_never_reused(self):
        first = wp.build_rows([], [{"name": "a"}, {"name": "b"}])
        self.assertEqual([r["ref"] for r in first], [1, 2])
        known = {r["sig"]: r["ref"] for r in first}
        gone = wp.build_rows(first, [{"name": "b"}], known, 2)
        self.assertEqual([r["ref"] for r in gone], [2])
        known.update({r["sig"]: r["ref"] for r in gone})
        back = wp.build_rows(gone, [{"name": "a"}, {"name": "b"}], known, 2)
        self.assertEqual([r["ref"] for r in back], [1, 2])

    def test_selector_order(self):
        rows = [{"ref": 1, "role": "button", "name": "Go", "testid": "go"},
                {"ref": 2, "role": "button", "name": "Go", "id": "g2"},
                {"ref": 3, "role": "link", "name": "Help", "w": 10, "h": 10,
                 "x": 5, "y": 6}]
        self.assertEqual(wp.selector_for(rows[0], rows), {"testid": "go"})
        self.assertEqual(wp.selector_for(rows[1], rows), {"id": "g2"})
        self.assertEqual(wp.selector_for(rows[2], rows),
                         {"role": "link", "name": "Help"})

    def test_clean_shortens_long_text(self):
        self.assertEqual(len(wp.clean("x" * 100)), wp.MAX_TEXT)

    def test_diff_finds_all_three_kinds(self):
        old = [{"sig": "a", "ref": 1, "name": "A"}, {"sig": "b", "ref": 2, "name": "B"}]
        new = [{"sig": "b", "ref": 2, "name": "B2"}, {"sig": "c", "ref": 3, "name": "C"}]
        plus, minus, tilde = wp.diff_against(old, new)
        self.assertEqual([r["ref"] for r in plus], [3])
        self.assertEqual([r["ref"] for r in minus], [1])
        self.assertEqual([(a["ref"], b["ref"]) for a, b in tilde], [(2, 2)])


if __name__ == "__main__":
    unittest.main()
