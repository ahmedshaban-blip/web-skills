"""The report shape, and the order the steps have to run in.

The report is the only thing the user reads, so its five fields, its ordering
rule and its closing question are tested rather than trusted. The step order is
tested for the same reason: a gate that can be skipped is not a gate.
"""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"
REPORT = SKILL_DIR / "references" / "report.md"
AUDIT = SKILL_DIR / "references" / "audit.md"
THIRD_PARTY = SKILL_DIR / "references" / "third-party.md"
FIELDS = ["Symptom", "You will notice", "Cause", "Location", "Evidence"]


def read(path):
    return path.read_text(encoding="utf-8")


class ReportShapeTest(unittest.TestCase):
    def test_the_five_fields_are_named_in_order(self):
        for page in (SKILL, REPORT, AUDIT):
            body = read(page)
            positions = [body.find(field) for field in FIELDS]
            self.assertNotIn(-1, positions, "%s is missing a field" % page.name)
            self.assertEqual(positions, sorted(positions), "%s lists the fields out of order" % page.name)

    def test_the_template_carries_all_five_fields(self):
        template = read(REPORT).split("```text", 1)[1].split("```", 1)[0]
        for field in FIELDS:
            self.assertIn(field + ":", template, "the template has no %s line" % field)

    def test_findings_are_ordered_by_impact(self):
        self.assertIn("Order by impact", read(REPORT))
        self.assertIn("Order by cause and impact", read(AUDIT))

    def test_the_severity_vocabulary_is_fixed(self):
        body = read(REPORT)
        for word in ("Critical", "High", "Medium", "Low"):
            self.assertIn("**%s**" % word, body)

    def test_a_finding_without_evidence_is_not_allowed(self):
        self.assertIn("No evidence, no line", read(AUDIT))
        self.assertIn("No cause, no finding", read(SKILL))

    def test_audit_mode_never_edits(self):
        self.assertIn("never edits code", read(SKILL))
        self.assertIn("never edits code", read(AUDIT))
        self.assertIn("Nothing is fixed in audit mode", read(REPORT))

    def test_the_report_ends_with_a_question(self):
        self.assertIn("Fix now?", read(REPORT))
        self.assertIn("## The closing question", read(REPORT))

    def test_the_delta_carries_a_before_and_an_after(self):
        body = read(REPORT)
        self.assertIn("Before:", body)
        self.assertIn("After:", body)
        self.assertIn("same profile", body)


class StepsTest(unittest.TestCase):
    def test_the_steps_run_in_order(self):
        body = read(SKILL)
        positions = [body.find("## Step %d" % n) for n in range(7)]
        self.assertNotIn(-1, positions)
        self.assertEqual(positions, sorted(positions))

    def test_the_mode_gate_comes_before_the_scope_and_detection(self):
        body = read(SKILL)
        mode = body.find("Mode, before anything else")
        scope = body.find("Scope, before detection")
        detect = body.find("Detect, in one pass")
        self.assertTrue(-1 < mode < scope < detect)

    def test_scope_is_asked_only_when_the_prompt_does_not_answer_it(self):
        self.assertIn("unless the prompt already answers it", read(SKILL))

    def test_the_script_the_skill_names_exists(self):
        named = re.findall(r"scripts/[\w.]+\.py", read(SKILL))
        self.assertTrue(named, "SKILL.md names no script")
        for rel in set(named):
            self.assertTrue((SKILL_DIR / rel).is_file(), "%s does not exist" % rel)

    def test_no_version_is_pinned_and_no_threshold_is_carried(self):
        self.assertIn("No version is pinned", read(SKILL))
        self.assertIn("no metric threshold is stated", read(SKILL))

    def test_a_rule_owned_by_another_skill_is_linked_not_restated(self):
        body = read(THIRD_PARTY)
        self.assertIn("web-ads-integration", body)
        self.assertIn("do not restate", body)


if __name__ == "__main__":
    unittest.main()
