"""One file per route, one contract, and the formats each one declares."""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
EXAMPLES = SKILL_DIR / "examples"


def read(path):
    return path.read_text(encoding="utf-8")


def example(name):
    return read(EXAMPLES / name)


class RouteContractTest(unittest.TestCase):
    ROUTES = {"adsense_route.js": "adsense", "admanager_route.js": "adManager",
              "ezoic_route.js": "ezoic", "house_route.js": "house"}

    def test_every_route_implements_the_contract(self):
        for name, rid in self.ROUTES.items():
            body = example(name)
            self.assertIn("id: '%s'" % rid, body, name)
            for member in ("formats:", "loadTag(", "define(", "show(", "refresh(", "destroy("):
                self.assertIn(member, body, "%s has no %s" % (name, member))
            self.assertIn("useRoute(", body, "%s does not register itself" % name)

    def test_a_bid_source_has_its_own_smaller_contract(self):
        body = example("aps_bids.js")
        self.assertIn("id: 'aps'", body)
        self.assertIn("prepare(", body)
        self.assertIn("useBids(", body)

    def test_every_declared_format_exists_in_the_core(self):
        formats = re.search(r"export const FORMATS = \[(.+?)\];", example("ads_core.js"), re.S).group(1)
        known = set(re.findall(r"'([a-z]+)'", formats))
        for name in self.ROUTES:
            declared = re.search(r"formats: \[(.+?)\]", example(name), re.S).group(1)
            for fmt in re.findall(r"'([a-z]+)'", declared):
                self.assertIn(fmt, known, "%s declares an unknown format: %s" % (name, fmt))



class VendorIsolationTest(unittest.TestCase):
    OWNERS = {
        "googlesyndication.com": "adsense_route.js",
        "doubleclick.net": "admanager_route.js",
        "amazon-adsystem.com": "aps_bids.js",
        "ezojs.com": "ezoic_route.js",
    }

    def test_a_network_stays_in_its_own_file(self):
        for domain, owner in self.OWNERS.items():
            for page in sorted(EXAMPLES.iterdir()):
                if page.name == owner:
                    continue
                self.assertNotIn(domain, read(page), "%s carries %s, which belongs to %s" % (page.name, domain, owner))

    def test_the_core_names_no_vendor(self):
        core = example("ads_core.js")
        for domain in self.OWNERS:
            self.assertNotIn(domain, core)
        self.assertNotIn("googletag", core)
        self.assertNotIn("adsbygoogle", core)

    def test_the_house_route_needs_no_vendor(self):
        body = example("house_route.js")
        self.assertIn("CONFIG.route.houseUrl", body)
        self.assertFalse("innerHTML" in body, "a remote creative must never be written as markup")


class SmokeTest(unittest.TestCase):
    def test_the_smoke_suite_runs_the_examples(self):
        js = SKILL_DIR / "tests" / "js"
        for name in ("smoke.mjs", "smoke_networks.mjs", "smoke_no_show.mjs", "stub_dom.mjs", "stub_gpt.mjs"):
            self.assertTrue((js / name).exists(), "missing %s" % name)
        smoke = read(js / "smoke.mjs")
        self.assertIn("../../examples/", smoke)

    def test_the_workflow_runs_it_and_it_is_blocking(self):
        workflow = read(SKILL_DIR.parent / ".github" / "workflows" / "web-ads-integration-ci.yml")
        self.assertIn("smoke.mjs", workflow)
        self.assertIn("smoke_networks.mjs", workflow)
        self.assertIn("smoke_no_show.mjs", workflow)
        self.assertNotIn("continue-on-error", workflow, "a samples step that cannot fail is not a check")
        self.assertIn("next build", workflow)
        self.assertIn("google-publisher-tag", workflow)


if __name__ == "__main__":
    unittest.main()
