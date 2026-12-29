"""The intensity level: asked before discovery, priced honestly, never a safety switch."""

import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"
INTENSITY = SKILL_DIR / "references" / "intensity.md"
AUDIT = SKILL_DIR / "references" / "audit.md"


def read(path):
    return path.read_text(encoding="utf-8")


class OrderTest(unittest.TestCase):
    def test_the_level_comes_after_the_framework_and_before_discovery(self):
        skill = read(SKILL)
        framework = skill.index("## Step 1 - Framework")
        network = skill.index("## Step 2 - Network")
        level = skill.index("## Step 3 - Ad intensity")
        discover = skill.index("## Step 4 - Discover")
        placement = skill.index("4b. Placement discovery")
        self.assertLess(framework, network)
        self.assertLess(network, level)
        self.assertLess(level, discover)
        self.assertLess(level, placement)

    def test_it_says_why_it_comes_first(self):
        body = read(INTENSITY)
        self.assertTrue("costs the tokens twice" in body)
        self.assertTrue("before the inventory is read" in body)


class LevelTest(unittest.TestCase):
    def test_three_levels_with_their_tradeoffs(self):
        skill = read(SKILL)
        for line in ("**Intensive** (the highest revenue", "**Normal** (revenue and reader experience balanced)",
                     "**Light** (less revenue, a comfortable read"):
            self.assertTrue(line in skill, "missing level: %s" % line)

    def test_each_level_is_priced_in_the_reference(self):
        body = read(INTENSITY)
        self.assertTrue("the price is paid here" in body)
        self.assertTrue("State the tradeoff, not just the name" in body)

    def test_the_level_changes_frequency_only(self):
        body = read(INTENSITY)
        self.assertTrue("Frequency, and nothing else." in body)
        self.assertTrue("A level raises frequency. It never lifts a safety rule." in body)

    def test_the_frequency_table_covers_every_level_and_format(self):
        body = read(INTENSITY)
        for level in ("Intensive", "Normal", "Light"):
            self.assertTrue("| %s |" % level in body, "no table row for %s" % level)
        for fmt in ("Display", "In-feed", "In-article", "Anchor", "Vignette", "Web interstitial", "Rewarded"):
            self.assertTrue(fmt in body, "missing format: %s" % fmt)

    def test_the_formats_are_priced_by_route(self):
        body = read(INTENSITY)
        self.assertTrue("Anchor, vignette and side rail are AdSense Auto ads formats" in body)
        self.assertTrue("The web interstitial and rewarded are Ad Manager" in body)


class InvariantTest(unittest.TestCase):
    def test_the_never_list_holds_at_every_level(self):
        body = read(INTENSITY)
        self.assertTrue("These hold at Intensive, Normal and Light, and are not negotiable" in body)
        for phrase in ("no content", "form", "shifts the layout"):
            self.assertTrue(phrase in body, "missing rule: %s" % phrase)

    def test_first_visit_is_defined(self):
        body = read(INTENSITY)
        for phrase in ("first page view of a session", "no interstitial and no vignette",
                       "consent has not resolved"):
            self.assertTrue(phrase in body.lower(), "first visit is missing: %s" % phrase)

    def test_the_skill_repeats_the_invariant(self):
        self.assertTrue("**Invariant at every level**" in read(SKILL))


class SignInTest(unittest.TestCase):
    def test_intensive_and_normal_may_show_a_unit(self):
        body = read(INTENSITY)
        self.assertTrue("Intensive and Normal may carry a display unit on the sign-in and sign-up pages" in body)

    def test_the_conditions_are_named(self):
        body = read(INTENSITY)
        for phrase in ("Never inside the form", "between the last field and the submit button",
                       "sticky over the submit button"):
            self.assertTrue(phrase in body, "missing condition: %s" % phrase)

    def test_light_keeps_them_ad_free(self):
        self.assertTrue("Light keeps both pages ad-free" in read(INTENSITY))


class AuditTest(unittest.TestCase):
    def test_an_audit_does_not_ask_for_a_level(self):
        self.assertTrue("Audit mode does not ask for a level" in read(INTENSITY))
        self.assertTrue("does not ask for an intensity level" in read(AUDIT))

    def test_an_audit_reports_which_level_it_behaves_like(self):
        body = read(INTENSITY)
        self.assertTrue("names the level that behaviour matches" in body)
        self.assertTrue("say which parts match which" in body)


if __name__ == "__main__":
    unittest.main()
