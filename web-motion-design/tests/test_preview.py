"""The preview generator's own tests. Standard library only.

Run from the skill folder:

    python -m unittest discover -s tests -v
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
sys.path.insert(0, str(ROOT / "scripts"))

from preview import catalogue, load, selection  # noqa: E402
from preview.errors import SpecError  # noqa: E402
from preview.render_page import payload, render  # noqa: E402
from preview.spec import normalize  # noqa: E402

SPEC = json.loads((ASSETS / "example-spec.json").read_text(encoding="utf-8"))


def fresh(**changes):
    spec = json.loads(json.dumps(SPEC))
    spec.update(changes)
    return spec


def normalize_or_fail(spec):
    return normalize(spec)


def problems_of(spec):
    with unittest.TestCase().assertRaises(SpecError) as caught:
        normalize(spec)
    return caught.exception.problems


class SpecValidation(unittest.TestCase):
    def test_the_example_is_valid(self):
        spec = normalize_or_fail(SPEC)
        self.assertEqual(len(spec["proposals"]), 12)
        self.assertEqual(len(spec["groups"]), 7)

    def test_a_missing_page_names_the_field(self):
        problems = problems_of({"proposals": SPEC["proposals"]})
        self.assertTrue(any(problem.startswith("page:") for problem in problems), problems)

    def test_missing_tokens_asks_for_the_project_tokens(self):
        spec = fresh()
        del spec["page"]["tokens"]
        problems = problems_of(spec)
        self.assertTrue(any("page.tokens" in problem and "read them from the project" in problem
                            for problem in problems), problems)

    def test_a_missing_colour_is_named(self):
        spec = fresh()
        del spec["page"]["tokens"]["colors"]["accent"]
        self.assertTrue(any("page.tokens.colors.accent" in problem for problem in problems_of(spec)))

    def test_a_bad_colour_is_refused(self):
        spec = fresh()
        spec["page"]["tokens"]["colors"]["accent"] = "lime"
        self.assertTrue(any("must be a hex colour" in problem for problem in problems_of(spec)))

    def test_an_unknown_key_gets_a_suggestion(self):
        spec = fresh()
        spec["proposals"][0]["motin"] = {"duration": 100}
        problems = problems_of(spec)
        self.assertTrue(any("unknown key 'motin'" in problem and "did you mean 'motion'" in problem
                            for problem in problems), problems)

    def test_an_unknown_row_lists_the_real_ones(self):
        spec = fresh()
        spec["proposals"][0]["row"] = "route-chang"
        problems = problems_of(spec)
        self.assertTrue(any("not a row in references/motion.md" in problem for problem in problems))
        self.assertTrue(any("route-page-change" in problem for problem in problems), problems)

    def test_a_duplicate_id_is_refused(self):
        spec = fresh()
        spec["proposals"][1]["id"] = spec["proposals"][0]["id"]
        self.assertTrue(any("duplicate proposal id" in problem for problem in problems_of(spec)))

    def test_a_target_must_be_a_block(self):
        spec = fresh()
        spec["proposals"][0]["targets"] = ["hero", "nowhere"]
        problems = problems_of(spec)
        self.assertTrue(any("'nowhere' is not a block id" in problem for problem in problems))
        self.assertTrue(any("known ids:" in problem for problem in problems))

    def test_a_group_must_be_declared(self):
        spec = fresh()
        spec["proposals"][0]["group"] = "nowhere"
        self.assertTrue(any("is not a declared group" in problem for problem in problems_of(spec)))

    def test_an_unknown_easing_lists_the_skill_ones(self):
        spec = fresh()
        spec["proposals"][0]["motion"] = {"easing": "ease-out-magic"}
        problems = problems_of(spec)
        self.assertTrue(any("unknown easing" in problem for problem in problems), problems)

    def test_a_proposal_needs_a_row(self):
        spec = fresh()
        del spec["proposals"][0]["row"]
        problems = problems_of(spec)
        self.assertTrue(any("needs a row from references/motion.md" in problem for problem in problems))


class SkillNumbers(unittest.TestCase):
    """Every number the page prints comes from the skill's own tables."""

    def setUp(self):
        self.spec = normalize_or_fail(SPEC)
        self.motion_md = (ROOT / "references" / "motion.md").read_text(encoding="utf-8")
        self.skill_md = (ROOT / "SKILL.md").read_text(encoding="utf-8")

    def test_the_bold_route_row_is_the_skills_1100_ms(self):
        motion = catalogue.resolve("route-page-change", "bold", 2)
        self.assertEqual(motion["duration"], 1100)
        self.assertEqual(motion["exit"], 620)
        self.assertEqual(motion["distance"], 36)
        self.assertIn("1100 ms fade + 36px", self.motion_md)
        self.assertIn("1100 / 620 ms", self.skill_md)

    def test_the_calm_route_row_is_the_skills_700_ms(self):
        motion = catalogue.resolve("route-page-change", "calm", 2)
        self.assertEqual(motion["duration"], 700)
        self.assertEqual(motion["exit"], 375)
        self.assertEqual(motion["distance"], 20)

    def test_the_medium_route_row_is_the_skills_950_ms(self):
        motion = catalogue.resolve("route-page-change", "medium", 2)
        self.assertEqual(motion["duration"], 950)
        self.assertEqual(motion["exit"], 500)

    def test_every_resolved_number_appears_in_the_skill_file(self):
        for row in catalogue.row_ids():
            for mode in ("calm", "medium", "bold"):
                motion = catalogue.resolve(row, mode, 3)
                if not motion["drawable"]:
                    continue
                self.assertIn("%d ms" % motion["duration"], self.motion_md,
                              "%s/%s prints %d ms" % (row, mode, motion["duration"]))
                self.assertIn(motion["phrase"], self.motion_md)

    def test_a_row_the_skill_does_not_time_says_so(self):
        motion = catalogue.resolve("scroll-linked-header", "calm")
        self.assertFalse(motion["drawable"])
        self.assertIn("Header sticks, no parallax", motion["phrase"])

    def test_the_mode_caps_come_from_the_skill(self):
        self.assertEqual(catalogue.defaults("calm")["cap"], 700)
        self.assertEqual(catalogue.defaults("medium")["cap"], 1000)
        self.assertEqual(catalogue.defaults("bold")["cap"], 1200)
        self.assertIn("≤ 1000 ms", self.skill_md)

    def test_the_mode_enter_exit_travel_and_stagger_are_the_skills(self):
        for mode, enter, exit_ms, distance, stagger in (
                ("calm", 700, 375, 20, 40), ("medium", 950, 500, 26, 55),
                ("bold", 1100, 620, 36, 65)):
            values = catalogue.defaults(mode)
            self.assertEqual((values["enter"], values["exit"]), (enter, exit_ms), mode)
            self.assertEqual(values["distance"], distance, mode)
            self.assertEqual(values["stagger"], stagger, mode)

    def test_the_easing_table_is_the_skills(self):
        self.assertEqual(catalogue.defaults("medium")["easing"], "ease-out cubic")
        self.assertIn("cubic-bezier(0.33, 1, 0.68, 1)", self.motion_md)

    def test_a_cards_numbers_follow_its_own_mode(self):
        card = self.spec["proposals"][2]  # list-item-enter
        self.assertEqual(card["modes"]["calm"]["duration"], 220)
        self.assertEqual(card["modes"]["medium"]["duration"], 450)
        self.assertEqual(card["modes"]["bold"]["duration"], 700)

    def test_the_total_and_the_cap_are_checked(self):
        motion = catalogue.resolve("list-item-enter", "medium", 3)
        self.assertEqual(motion["total"], 450 + 2 * 35)
        self.assertFalse(motion["over_cap"])


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = normalize_or_fail(SPEC)
        cls.page = render(cls.spec)

    def test_every_group_has_a_checkbox_and_a_count(self):
        for group in self.spec["groups"]:
            self.assertIn('data-group="%s"' % group["id"], self.page)
            self.assertIn('data-count="%d"' % len(group["proposals"]), self.page)
        self.assertEqual(self.page.count('data-act="choose-group"'), len(self.spec["groups"]))
        self.assertEqual(self.page.count("0 / 2 chosen"), 5)

    def test_every_card_has_a_checkbox_and_three_modes(self):
        self.assertEqual(self.page.count('data-act="choose"'), len(self.spec["proposals"]))
        for mode in ("calm", "medium", "bold"):
            self.assertEqual(self.page.count('class="panel" data-mode="%s"' % mode), 12)
            self.assertEqual(self.page.count('data-mode="%s" aria-pressed' % mode), 12)

    def test_a_card_carries_its_chosen_state_in_the_card(self):
        self.assertIn('data-chosen="false"', self.page)
        self.assertIn(".card[data-chosen=\"true\"]", (ASSETS / "preview.css").read_text())

    def test_the_summary_panel_copies_and_selects(self):
        self.assertIn('id="copy"', self.page)
        self.assertIn('id="select"', self.page)
        self.assertIn('id="summary-text"', self.page)
        self.assertIn("execCommand", (ASSETS / "preview.js").read_text())

    def test_the_page_asks_for_nothing(self):
        self.assertNotRegex(self.page, r"https?://")
        self.assertNotRegex(self.page, r"<script[^>]+src=")
        self.assertNotRegex(self.page, r"<link[^>]+href=\"(?!data:)")
        self.assertNotRegex(self.page, r"@import")
        self.assertNotRegex(self.page, r"\bfetch\(")
        self.assertNotRegex(self.page, r"XMLHttpRequest")

    def test_it_starts_with_full_motion(self):
        css = (ASSETS / "preview.css").read_text()
        script = (ASSETS / "preview.js").read_text()
        # a comment may name the setting; a rule or a query must not read it
        without_comments = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        without_comments = re.sub(r"/\*.*?\*/", "", script, flags=re.S)
        self.assertNotIn("prefers-reduced-motion", without_comments)
        self.assertNotIn("prefers-reduced-motion", re.sub(r"/\*.*?\*/", "", script, flags=re.S))
        self.assertNotIn("matchMedia", script)
        self.assertIn("--dur-enter", css)

    def test_the_reduced_switch_is_labelled_preview_only(self):
        self.assertIn("PREVIEW ONLY", self.page)
        self.assertIn("Preview-only toggle", self.page)

    def test_mode_and_speed_are_driven_by_longhands(self):
        css = (ASSETS / "preview.css").read_text()
        self.assertNotRegex(css, r"(?<!-)transition:\s*[^;]*var\(")
        self.assertNotRegex(css, r"(?<!-)animation:\s*[^;]*var\(")
        for longhand in ("transition-property", "transition-duration",
                         "transition-timing-function", "transition-delay",
                         "animation-name", "animation-duration", "animation-fill-mode"):
            self.assertIn(longhand, css)

    def test_the_code_block_is_longhand_too(self):
        from preview import css_snippet
        prop = self.spec["proposals"][0]
        css = css_snippet.snippet(prop, prop["modes"]["bold"])
        self.assertIn("transition-property:", css)
        self.assertIn("transition-duration: 1100ms;", css)
        self.assertNotRegex(css, r"(?<!-)transition:\s")
        self.assertNotRegex(css, r"(?<!-)animation:\s")

    def test_the_payload_carries_every_mode(self):
        data = payload(self.spec)
        for prop in data["proposals"]:
            self.assertEqual(set(prop["modes"]), {"calm", "medium", "bold"})
            for motion in prop["modes"].values():
                self.assertIn("duration", motion)
                self.assertIn("shape", motion)


class CopyText(unittest.TestCase):
    def setUp(self):
        self.spec = normalize_or_fail(SPEC)

    def test_nothing_chosen(self):
        text = selection.selection_text(self.spec, set(), {}, "dark")
        self.assertIn("0 of 12 chosen", text)
        self.assertIn("Left out: 12 of 12", text)
        self.assertNotIn("Navigation", text)

    def test_two_chosen_in_two_groups_with_their_own_modes(self):
        chosen = {"rows-stagger", "dialog-open"}
        modes = {"rows-stagger": "bold", "dialog-open": "calm"}
        text = selection.selection_text(self.spec, chosen, modes, "light")
        self.assertIn("Default mode: medium | Theme: light | 2 of 12 chosen", text)
        self.assertIn("Lists\n- 03 Three invoices arrive in order [list-item-enter] - Bold, 700 ms", text)
        self.assertIn("Overlays\n- 05 The invoice opens as a dialog [modal-dialog] - Calm, 420 ms", text)
        self.assertIn("Left out: 10 of 12", text)

    def test_all_chosen(self):
        chosen = {prop["id"] for prop in self.spec["proposals"]}
        text = selection.selection_text(self.spec, chosen, {}, "dark")
        self.assertIn("All 12 chosen", text)
        self.assertNotIn("Left out", text)

    def test_a_flip_line_carries_its_degrees(self):
        text = selection.selection_text(self.spec, {"detail-card-turn"},
                                        {"detail-card-turn": "bold"}, "dark")
        self.assertIn("[3d-flip-turn] - Bold, 1100 ms, 11 degrees", text)
        calm = selection.selection_text(self.spec, {"detail-card-turn"},
                                        {"detail-card-turn": "calm"}, "dark")
        self.assertIn("[3d-flip-turn] - Calm, 700 ms, 4 degrees", calm)

    def test_a_row_the_skill_does_not_time_reads_as_not_timed(self):
        text = selection.selection_text(self.spec, {"header-state"}, {}, "dark")
        self.assertIn("[scroll-linked-header] - Calm, not timed", text)


@unittest.skipUnless(shutil.which("node"), "node is not installed, so the page's own copy text "
                                            "cannot be run; the CI job runs it with node present")
class CopyTextParity(unittest.TestCase):
    """The page builds the pasted text itself; it must match the Python one exactly."""

    def test_the_script_and_the_module_agree(self):
        script = (ASSETS / "preview.js").read_text(encoding="utf-8")
        block = re.search(r"/\* -- selection text: begin -- \*/(.+?)/\* -- selection text: end -- \*/",
                          script, re.S)
        self.assertIsNotNone(block, "the marked selection-text block is gone")
        spec = normalize_or_fail(SPEC)
        state = payload(spec)
        state.update({"chosen": {"rows-stagger": True, "dialog-open": True},
                      "modes": {"rows-stagger": "bold", "dialog-open": "calm"},
                      "theme": "light"})
        harness = "%s\nexport const state = %s;\nconsole.log(selectionText(state));\n" % (
            block.group(1), json.dumps(state))
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "copy.mjs"
            path.write_text(harness, encoding="utf-8")
            result = subprocess.run(["node", str(path)], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[:600])
        expected = selection.selection_text(spec, {"rows-stagger", "dialog-open"},
                                            {"rows-stagger": "bold", "dialog-open": "calm"}, "light")
        self.assertEqual(result.stdout.rstrip("\n"), expected.rstrip("\n"))


class CommittedDemo(unittest.TestCase):
    def test_the_demo_in_the_repo_is_what_the_generator_writes(self):
        spec = normalize_or_fail(load.load(str(ASSETS / "example-spec.json")))
        built = render(spec)
        committed = (ASSETS / "example-preview.html").read_text(encoding="utf-8")
        self.assertEqual(len(built), len(committed),
                         "the committed demo is stale: rebuild it with "
                         "python3 scripts/motion_preview.py build assets/example-spec.json "
                         "-o assets/example-preview.html")
        self.assertEqual(built, committed)

    def test_the_committed_demo_asks_for_nothing(self):
        committed = (ASSETS / "example-preview.html").read_text(encoding="utf-8")
        self.assertNotRegex(committed, r"https?://")
        self.assertLess(len(committed), 400 * 1024)


if __name__ == "__main__":
    unittest.main()
