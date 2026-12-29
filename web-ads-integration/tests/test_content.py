"""The mode gate, the framework choice, and the order of the steps."""

import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "SKILL.md"


def read(path):
    return path.read_text(encoding="utf-8")


class ModeGateTest(unittest.TestCase):
    def test_the_gate_opens_the_skill(self):
        skill = read(SKILL)
        gate = skill.index("## Step 0 - Mode, before anything else")
        self.assertLess(gate, skill.index("## Step 1"), "a step precedes the gate")
        self.assertTrue("Nothing comes before this question" in skill)

    def test_both_modes_are_named(self):
        skill = read(SKILL)
        self.assertTrue("**Integration mode" in skill)
        self.assertTrue("**Audit mode" in skill)

    def test_audit_points_at_its_cases_and_never_edits(self):
        skill = read(SKILL)
        self.assertTrue("references/audit.md" in skill, "the gate does not link audit.md")
        self.assertTrue("It **never edits code**" in skill)

    def test_audit_never_runs_on_an_empty_site(self):
        skill = read(SKILL)
        self.assertTrue("already has ads" in skill)
        self.assertTrue("Audit mode never runs on a site with no ads" in skill)

    def test_audit_scope_is_asked(self):
        self.assertTrue("one named page, several pages, or every page" in read(SKILL))


class FrameworkTest(unittest.TestCase):
    def test_the_framework_choice_comes_before_discover(self):
        skill = read(SKILL)
        self.assertTrue("## Step 1 - Framework, before the rest" in skill)
        self.assertLess(skill.index("## Step 1 - Framework"), skill.index("## Step 4 - Discover"))

    def test_the_three_frameworks_are_offered(self):
        skill = read(SKILL)
        self.assertTrue("**React, Next.js, plain HTML/CSS/JS.**" in skill)
        self.assertTrue("one or several answers" in skill)

    def test_nothing_starts_before_the_answer(self):
        skill = read(SKILL)
        self.assertTrue("Nothing starts until the user answers" in skill)
        self.assertTrue("then the framework, then the network, then the intensity level" in skill)

    def test_an_uncovered_framework_is_not_promised(self):
        skill = read(SKILL)
        self.assertTrue("this skill's adapters do not cover it" in skill)


class StageTest(unittest.TestCase):
    def test_eight_steps_in_order(self):
        skill = read(SKILL)
        heads = ["## Step 1 - Framework", "## Step 2 - Network", "## Step 3 - Ad intensity",
                 "## Step 4 - Discover", "## Step 5 - Interview", "## Step 6 - Plan",
                 "## Step 7 - Execute", "## Step 8 - Verify and summarize"]
        positions = [skill.index(h) for h in heads]
        self.assertEqual(positions, sorted(positions))

    def test_questions_come_before_code(self):
        skill = read(SKILL)
        self.assertTrue("Ask all questions **before writing any code**" in skill)
        self.assertTrue("wait for explicit approval" in skill)
        self.assertTrue("never remove an existing dependency" in skill.lower())

    def test_the_script_is_named_and_run_once(self):
        skill = read(SKILL)
        self.assertTrue("scripts/page_map.py" in skill)
        self.assertTrue("Do not grep for pages" in skill)
        self.assertTrue(".ads/run.json" in skill)


if __name__ == "__main__":
    unittest.main()
