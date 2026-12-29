"""The prerequisite checklist: exhaustive, ordered, and it never invents a value."""

import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"
PRE = SKILL_DIR / "references" / "prerequisites.md"


def read(path):
    return path.read_text(encoding="utf-8")


class ScopeTest(unittest.TestCase):
    def test_it_covers_both_routes(self):
        body = read(PRE)
        for heading in ("## AdSense", "## Ad Manager", "## Ad Manager with bidding partners",
                        "## Amazon Publisher Services", "## Ezoic", "## A house ad server"):
            self.assertTrue(heading in body, "missing section: %s" % heading)

    def test_every_adsense_item_is_there(self):
        body = read(PRE)
        for phrase in ("Add the site", "Verify ownership", "review status", "publisher ID",
                       "data-ad-slot", "ad code", "ads.txt", "consent platform",
                       "policy centre"):
            self.assertTrue(phrase in body, "missing item: %s" % phrase)

    def test_every_ad_manager_item_is_there(self):
        body = read(PRE)
        for phrase in ("network code", "Ad units", "line item", "GPT tag", "Web interstitial", "Rewarded"):
            self.assertTrue(phrase in body, "missing item: %s" % phrase)

    def test_the_review_window_is_stated(self):
        self.assertTrue("two to four weeks" in read(PRE))

    def test_a_line_item_is_required(self):
        self.assertTrue("An ad unit with no line item returns nothing" in read(PRE))


class PageTest(unittest.TestCase):
    def test_the_exact_pages_are_named(self):
        body = read(PRE)
        for url in ("https://adsense.google.com",
                    "https://support.google.com/adsense/answer/12169212",
                    "https://support.google.com/adsense/answer/7584263",
                    "https://support.google.com/adsense/answer/12131223",
                    "https://support.google.com/adsense/answer/105516",
                    "https://support.google.com/adsense/answer/9274025",
                    "https://support.google.com/adsense/answer/12171612",
                    "https://support.google.com/adsense/answer/13554116",
                    "https://admanager.google.com",
                    "https://support.google.com/admanager/answer/7674889",
                    "https://support.google.com/admanager/answer/10477477",
                    "https://support.google.com/admanager/answer/9840201",
                    "https://support.google.com/admanager/answer/9116812",
                    "https://developers.google.com/publisher-tag/guides/get-started"):
            self.assertTrue(url in body, "missing page: %s" % url)


class NoInventionTest(unittest.TestCase):
    def test_a_missing_value_stops_the_step(self):
        body = read(PRE)
        self.assertTrue("A missing value stops the step" in body)
        self.assertTrue("There is no third option" in body)

    def test_no_placeholder_is_allowed(self):
        body = read(PRE)
        self.assertTrue("Never invent an ID" in body)
        self.assertTrue("never leave a placeholder that looks real" in body)

    def test_the_skill_repeats_the_rule(self):
        skill = read(SKILL)
        self.assertTrue("A missing value stops the step" in skill)
        self.assertTrue("No invented ID and no real-looking placeholder" in skill)

    def test_the_skill_points_at_the_checklist(self):
        self.assertTrue("prerequisites.md" in read(SKILL))


if __name__ == "__main__":
    unittest.main()
