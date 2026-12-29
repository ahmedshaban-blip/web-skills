"""No pinned versions, no vendor import in examples, honest scope, caps, proof."""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"
REF_DIR = SKILL_DIR / "references"
EXAMPLES = SKILL_DIR / "examples"
VERSION = re.compile(r"\b\d+\.\d+\.\d+\b")
REAL_ID = re.compile(r"(ca-pub-|pub-)\d{8,}|/1[0-9]{7}\b")
MARKDOWN = [SKILL] + sorted(REF_DIR.glob("*.md"))


def read(path):
    return path.read_text(encoding="utf-8")


class NoPinnedVersionTest(unittest.TestCase):
    def test_no_version_string_anywhere(self):
        for page in MARKDOWN:
            found = VERSION.findall(read(page))
            self.assertEqual(found, [], "%s pins %s" % (page.name, found))

    def test_no_version_table(self):
        for page in MARKDOWN:
            for line in read(page).splitlines():
                self.assertIsNone(re.match(r"\|\s*`?\w+`?\s*\|\s*\d+\.\d+", line),
                                  "%s has a version table row" % page.name)

    def test_the_procedure_is_stated(self):
        body = read(REF_DIR / "versions.md")
        for phrase in ("project's own manifest", "vendor's own page", "the date you read it",
                       "marked deprecated"):
            self.assertTrue(phrase in body, "versions.md is missing: %s" % phrase)

    def test_the_skill_says_it_pins_nothing(self):
        self.assertTrue("No version is pinned" in read(SKILL))
        self.assertTrue("This skill pins no version" in read(REF_DIR / "versions.md"))

    def test_the_tag_is_a_url_not_a_version(self):
        body = read(REF_DIR / "versions.md")
        self.assertTrue("The vendor tag is a URL, not a version" in body)
        self.assertTrue("Never copy the file into the repo" in body)


class ExampleTest(unittest.TestCase):
    ALLOWED = ("react",)

    def test_examples_import_only_the_framework_and_each_other(self):
        for page in sorted(EXAMPLES.iterdir()):
            for line in read(page).splitlines():
                if not line.strip().startswith("import "):
                    continue
                if "from" in line:
                    target = line.split("from")[-1].strip().strip(";").strip("'\"")
                else:
                    target = line.split("'")[1] if "'" in line else line
                if target.startswith(".") or target in self.ALLOWED:
                    continue
                self.fail("%s imports %s" % (page.name, target))

    def test_the_tag_comes_from_google(self):
        self.assertIn("https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js",
                      read(EXAMPLES / "adsense_route.js"))
        self.assertIn("https://securepubads.g.doubleclick.net/tag/js/gpt.js",
                      read(EXAMPLES / "admanager_route.js"))
        for page in EXAMPLES.iterdir():
            self.assertNotIn("cdn.jsdelivr", read(page), page.name)

    def test_no_real_looking_id_ships_in_an_example(self):
        for page in EXAMPLES.iterdir():
            self.assertIsNone(REAL_ID.search(read(page)), "%s carries a real-looking id" % page.name)

    def test_an_example_does_not_invent_a_unit(self):
        self.assertTrue("ask the user, do not invent one" in read(EXAMPLES / "ads_core.js"))


class HonestScopeTest(unittest.TestCase):
    def test_each_route_says_what_ships(self):
        body = read(REF_DIR / "decisions.md")
        for name in ("Ezoic", "Mediavine", "Raptive", "Amazon Publisher", "Criteo", "OpenX"):
            self.assertTrue(name in body, "decisions.md is missing %s" % name)
        self.assertGreaterEqual(body.count("no file"), 2)
        networks = read(REF_DIR / "networks.md")
        self.assertTrue("Networks that ship no code here" in networks)
        self.assertTrue("Open Bidding" in networks)

    def test_adsense_limits_are_stated(self):
        body = read(REF_DIR / "decisions.md")
        self.assertTrue("AdSense has no rewarded format" in body)
        self.assertTrue("AdSense has no test ad units" in body)
        web = read(REF_DIR / "verification.md")
        self.assertTrue("publishes no test ad units" in web)
        self.assertTrue("data-adtest" in web)

    def test_the_interstitial_equivalent_is_stated(self):
        skill = read(SKILL)
        self.assertTrue("the interstitial equivalent is a vignette or an Ad Manager web interstitial" in skill)
        self.assertTrue("AdSense has no rewarded format" in skill)

    def test_approval_gates_serving(self):
        self.assertTrue("site approval gates serving" in read(SKILL))
        self.assertTrue("two to four weeks" in read(REF_DIR / "prerequisites.md"))

    def test_the_skill_says_it_out_loud(self):
        skill = read(SKILL)
        self.assertTrue("Every named network ships code" in skill)
        self.assertTrue("A format is the route's limit, not the network's" in skill)


class CapTest(unittest.TestCase):
    def test_the_caps_are_his_choice(self):
        skill = read(SKILL)
        self.assertTrue("Refresh and frequency caps are the user's numbers" in skill)
        body = read(REF_DIR / "frameworks.md")
        self.assertTrue("The user's cap decides" in body)
        self.assertFalse("recommend" in body.lower())

    def test_google_own_floor_is_stated(self):
        self.assertTrue("every 30 seconds" in read(REF_DIR / "frameworks.md"))


class ProofTest(unittest.TestCase):
    def test_a_failed_fill_is_explained(self):
        body = read(REF_DIR / "verification.md")
        for phrase in ("already associated with another slot", "the slot is not listed at all",
                       "the console shows no ad returned", "googletag.openConsole()"):
            self.assertTrue(phrase in body, "verification.md is missing: %s" % phrase)

    def test_it_says_what_proves_nothing(self):
        body = read(REF_DIR / "verification.md")
        self.assertTrue("What proves nothing" in body)
        self.assertTrue("local development server does not serve" in body)

    def test_policy_gates_are_real(self):
        body = read(REF_DIR / "policy-gates.md")
        for phrase in ("invalid traffic", "child-directed", "ads.txt", "withdraw consent"):
            self.assertTrue(phrase in body, "policy-gates.md is missing: %s" % phrase)


if __name__ == "__main__":
    unittest.main()
