"""The report shape, and the order the steps have to run in.

The report is the only thing the person reads, so its two layers are tested
rather than trusted: the verdict first, three findings of three lines, labels
in no fixed language, the appendix last, a real choice at the end.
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
LABELS = [field + ":" for field in FIELDS]
ARABIC = re.compile(r"[\u0600-\u06FF]")
FENCE = "```text"


def read(path):
    return path.read_text(encoding="utf-8")


def blocks(body):
    return [chunk.split("```", 1)[0] for chunk in body.split(FENCE)[1:]]


class ReportShapeTest(unittest.TestCase):
    def test_the_five_fields_are_named_in_order(self):
        for page in (SKILL, REPORT, AUDIT):
            body = read(page)
            positions = [body.find(field) for field in FIELDS]
            self.assertNotIn(-1, positions, "%s is missing a field" % page.name)
            self.assertEqual(positions, sorted(positions), "%s lists them out of order" % page.name)

    def test_the_page_the_user_reads_carries_no_field_labels(self):
        layer_one = blocks(read(REPORT))[0]
        for label in LABELS:
            self.assertNotIn(label, layer_one, "layer one carries %s" % label)

    def test_the_template_hardcodes_no_language(self):
        body = read(REPORT)
        self.assertIsNone(ARABIC.search(body), "the template carries a fixed language")
        self.assertEqual(blocks(body)[0].count("<label"), 3, "the three lines have no labels")

    def test_the_verdict_opens_the_report(self):
        self.assertIn("verdict", blocks(read(REPORT))[0].strip().splitlines()[0])

    def test_three_findings_of_three_lines_at_most(self):
        body = read(REPORT)
        for rule in ("Three findings at most", "Three lines per finding", "how many are there"):
            self.assertIn(rule, body)

    def test_the_appendix_carries_the_five_fields_and_the_cases(self):
        section = read(REPORT).split("## Layer two", 1)[1]
        positions = [section.find(field) for field in FIELDS]
        self.assertNotIn(-1, positions, "the appendix drops a data point")
        self.assertEqual(positions, sorted(positions))
        self.assertIn("case list", section)
        self.assertIn("**The counts**", section)

    def test_the_appendix_comes_after_layer_one(self):
        body = read(REPORT)
        self.assertTrue(-1 < body.find("## Layer one") < body.find("## Layer two"))

    def test_a_number_becomes_an_effect(self):
        body = read(REPORT)
        self.assertIn("A number becomes an effect", body)
        self.assertIn("A number they did not ask for", body)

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

    def test_the_question_closes_layer_one_and_offers_counts(self):
        body = read(REPORT)
        self.assertIn("## The closing question", body)
        self.assertIn("The last line of layer one", body)
        self.assertIn("how many findings it covers, in words", body)

    def test_what_is_not_proven_is_one_or_two_sentences(self):
        body = read(REPORT)
        self.assertIn("One or two sentences", body)
        self.assertIn("Not a list of ids", body)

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

    def test_step_four_sends_the_writer_to_both_layers(self):
        self.assertIn("two layers", read(SKILL))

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
