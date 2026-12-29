"""Every cause of an ad not appearing is written down, sourced, and wired in."""

import json
import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"
REF_DIR = SKILL_DIR / "references"
NO_SHOW = REF_DIR / "no-show.md"
NEVER = REF_DIR / "never-touch-the-app.md"
AUDIT = REF_DIR / "audit.md"
RULES = SKILL_DIR / "scripts" / "preflight_rules.json"


def read(path):
    return path.read_text(encoding="utf-8")


def rows():
    return re.findall(r"^\| ([A-Z]\db?) \| (.+?) \| (.+?) \| (.+?) \| (.+?) \|$", read(NO_SHOW), re.M)


class StructureTest(unittest.TestCase):
    def test_it_opens_as_a_reference(self):
        body = read(NO_SHOW)
        self.assertTrue(body.startswith("# "))
        self.assertIn("Read this when", body)

    def test_the_golden_rule_is_stated_both_ways(self):
        body = read(NO_SHOW)
        self.assertIn("The test ad renders and the real one does not", body)
        self.assertIn("The test ad does not render either", body)
        self.assertIn("https://developers.google.com/publisher-tag/samples/display-test-ad", body)

    def test_the_log_comes_first(self):
        body = read(NO_SHOW)
        self.assertIn("window.__adsLog", body)
        self.assertIn("diagnose()", body)
        self.assertIn("Zero lines is a finding", body)

    def test_every_category_is_there(self):
        body = read(NO_SHOW)
        for heading in ("## A. Code and timing", "## B. Ids and setup", "## C. Demand and fill",
                        "## D. Device and environment", "## E. Consent and compliance",
                        "## F. Route-specific", "## G. Platform and page"):
            self.assertIn(heading, body)

    def test_the_diagnosis_table_is_there(self):
        body = read(NO_SHOW)
        self.assertIn("## The diagnosis table", body)
        self.assertIn("| Symptom | Most likely | Start at |", body)
        self.assertIn("test ads render, real ones do not", body)

    def test_it_says_what_the_code_cannot_fix(self):
        body = read(NO_SHOW)
        self.assertIn("## What the code cannot fix", body)
        self.assertIn("the skill guarantees code, not fill", body.lower())


class CauseTest(unittest.TestCase):
    def test_every_row_carries_a_source(self):
        found = rows()
        self.assertGreaterEqual(len(found), 30, "the cause list is thinner than the field notes")
        for case, _, _, _, source in found:
            self.assertTrue("https://" in source or "prerequisites.md" in source, "%s has no source" % case)

    def test_no_id_is_repeated(self):
        ids = [row[0] for row in rows()]
        self.assertEqual(len(ids), len(set(ids)), "a cause id is repeated")

    def test_every_preflight_case_is_written_down(self):
        body = read(NO_SHOW) + read(NEVER)
        for rule in json.loads(read(RULES))["rules"]:
            self.assertIn(rule["id"], body, "%s is checked but never explained" % rule["id"])


class NeverTouchTest(unittest.TestCase):
    def test_the_five_rules_are_there(self):
        body = read(NEVER)
        for phrase in ("The work is additive", "Use the app's own way of reaching things",
                       "An ad never blocks the app", "No refactor, rename, reorder or cleanup",
                       "Proof, not promises"):
            self.assertIn(phrase, body)

    def test_his_case_is_there(self):
        body = read(NEVER)
        self.assertIn("AdCore.instance", body)
        self.assertIn("context.read", body)
        self.assertIn("the result page never opened", body)

    def test_the_diff_guard_is_described(self):
        body = read(NEVER)
        self.assertIn("--diff-guard", body)
        self.assertIn("more than one file outside the ad surface", body.lower())

    def test_the_skill_carries_the_rule(self):
        skill = read(SKILL)
        self.assertIn("The app's logic is never touched", skill)
        self.assertIn("never-touch-the-app.md", skill)

    def test_every_rule_carries_a_source(self):
        for rule in json.loads(read(RULES))["rules"]:
            self.assertTrue("https://" in rule["source"] or rule["source"].endswith(".md"), rule["id"])

    def test_the_preflight_says_what_it_cannot_see(self):
        self.assertIn("It cannot see the account", read(NO_SHOW))


class WiringTest(unittest.TestCase):
    def test_the_skill_runs_the_preflight(self):
        skill = read(SKILL)
        self.assertIn("scripts/preflight.py", skill)
        self.assertIn("no-show.md", skill)

    def test_the_audit_runs_it_first(self):
        self.assertIn("scripts/preflight.py", read(AUDIT))

    def test_verification_points_at_the_log(self):
        body = read(REF_DIR / "verification.md")
        self.assertIn("diagnose()", body)
        self.assertIn("no-show.md", body)

    def test_consent_explains_a_gate_that_never_opens(self):
        body = read(REF_DIR / "consent.md")
        self.assertIn("A gate that never opens", body)
        self.assertIn("consent not resolved", body)


if __name__ == "__main__":
    unittest.main()
