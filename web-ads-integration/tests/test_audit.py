"""Audit mode: every case is there, per framework and per route, and it asks first."""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"
AUDIT = SKILL_DIR / "references" / "audit.md"

GROUPS = [("S", 4), ("C", 5), ("L", 5), ("R", 4), ("F", 4), ("Y", 5), ("V", 4), ("X", 4), ("N", 5), ("W", 6)]
APPLIES = {"all", "spa", "mpa", "adsense", "admanager"}


def read(path):
    return path.read_text(encoding="utf-8")


def rows():
    return re.findall(r"^\| ([A-Z]\d) \| ([a-z, ]+) \| (.+?) \| (.+?) \|$", read(AUDIT), re.M)


class GateTest(unittest.TestCase):
    def test_the_gate_points_at_the_audit_cases(self):
        skill = read(SKILL)
        self.assertTrue("references/audit.md" in skill)
        self.assertTrue("It **never edits code**" in skill)

    def test_the_gate_names_all_three_scopes(self):
        self.assertTrue("one named page, several pages, or every page" in read(SKILL))


class CaseTest(unittest.TestCase):
    def test_every_group_and_case_is_present(self):
        body = read(AUDIT)
        for prefix, count in GROUPS:
            for number in range(1, count + 1):
                self.assertTrue("| %s%d |" % (prefix, number) in body, "%s%d is missing" % (prefix, number))

    def test_no_case_id_is_repeated(self):
        ids = [row[0] for row in rows()]
        self.assertEqual(len(ids), sum(count for _, count in GROUPS))
        self.assertEqual(len(ids), len(set(ids)), "a case id is repeated")

    def test_the_ten_groups_are_there(self):
        heads = re.findall(r"^### \d+\. (.+)$", read(AUDIT), re.M)
        self.assertEqual(len(heads), 10)
        for name in ("Script and units", "Consent", "Layout", "Routing and lifecycle",
                     "Formats and rewards", "Policy", "Readiness and versions",
                     "Failure and proof", "Networks and mediation", "Why nothing renders"):
            self.assertTrue(name in heads, "missing group: %s" % name)


class AppliesToTest(unittest.TestCase):
    def test_every_case_names_what_it_applies_to(self):
        for cid, applies, _, _ in rows():
            self.assertTrue(applies in APPLIES, "%s has applies-to '%s'" % (cid, applies))

    def test_the_spa_cases_are_spa(self):
        found = {cid: applies for cid, applies, _, _ in rows()}
        for cid in ("S4", "R1", "R2", "R3"):
            self.assertEqual(found[cid], "spa", cid)

    def test_the_adsense_cases_are_adsense(self):
        found = {cid: applies for cid, applies, _, _ in rows()}
        for cid in ("L4", "Y5", "V1"):
            self.assertEqual(found[cid], "adsense", cid)

    def test_the_ad_manager_cases_are_ad_manager(self):
        found = {cid: applies for cid, applies, _, _ in rows()}
        for cid in ("C4", "F2", "F3", "F4", "V4"):
            self.assertEqual(found[cid], "admanager", cid)

    def test_the_why_nothing_renders_cases_are_there(self):
        found = {cid: applies for cid, applies, _, _ in rows()}
        self.assertEqual(found["W4"], "spa")
        self.assertEqual(found["W5"], "admanager")
        self.assertEqual(found["W1"], "all")

    def test_a_case_that_does_not_apply_is_not_a_failure(self):
        body = read(AUDIT)
        self.assertTrue("not run on a plain HTML site" in body)
        self.assertTrue("does not report those as failures" in body)


class VersionCaseTest(unittest.TestCase):
    def test_v3_classifies_instead_of_comparing(self):
        row = [r for r in rows() if r[0] == "V3"][0]
        self.assertTrue("classified as material or routine" in row[3])

    def test_the_two_classes_are_defined(self):
        body = read(AUDIT)
        self.assertTrue("**Material**" in body)
        self.assertTrue("**Routine**" in body)

    def test_a_bare_newer_version_is_not_a_choice(self):
        self.assertTrue("is not an acceptable choice" in read(AUDIT))

    def test_the_user_decides_and_the_audit_never_updates(self):
        body = read(AUDIT)
        self.assertTrue("The decision is always the user's" in body)
        self.assertTrue("never performs an update on its own" in body)


class ReportTest(unittest.TestCase):
    def test_a_line_has_the_four_parts(self):
        body = read(AUDIT)
        for part in ("PASS", "PROBLEM", "severity", "file:line"):
            self.assertTrue(part in body, "the report is missing: %s" % part)

    def test_severity_is_defined(self):
        body = read(AUDIT)
        for word in ("**Critical**", "**High**", "**Medium**", "**Low**"):
            self.assertTrue(word in body, "severity is missing: %s" % word)

    def test_it_asks_before_fixing(self):
        body = read(AUDIT).lower()
        self.assertTrue("fix these now?" in body)
        self.assertTrue("it does not fix, refactor, reformat" in body)

    def test_it_does_not_guess_without_a_browser(self):
        self.assertTrue("not run, needs a browser" in read(AUDIT))

    def test_an_empty_site_is_not_audited(self):
        self.assertTrue("no ad code, say so and stop" in read(AUDIT))


if __name__ == "__main__":
    unittest.main()
