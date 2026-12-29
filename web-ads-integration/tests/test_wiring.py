"""One call per format, one loader per route, the consent gate, and slot cleanup."""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"
REF_DIR = SKILL_DIR / "references"
EXAMPLES = SKILL_DIR / "examples"


def read(path):
    return path.read_text(encoding="utf-8")


def example(name):
    return read(EXAMPLES / name)


class FormatTest(unittest.TestCase):
    def rows(self):
        body = read(REF_DIR / "frameworks.md")
        table = body.split("## One call per format")[1].split("## Reserve the height")[0]
        return [line for line in table.splitlines() if line.startswith("| ") and "---" not in line][1:]

    def test_one_row_per_format_family(self):
        rows = self.rows()
        self.assertEqual(len(rows), 6)
        for line in rows:
            self.assertEqual(len(line.split("|")[1:-1]), 4, line)

    def test_the_routes_are_named_per_row(self):
        rows = self.rows()
        self.assertTrue("AdSense or Ad Manager" in rows[0])
        self.assertTrue("AdSense Auto ads" in rows[3])
        self.assertTrue("Ad Manager" in rows[4] and "Ad Manager" in rows[5])

    def test_native_is_a_real_format_on_the_google_routes(self):
        native = self.rows()[1]
        self.assertTrue("Ad Manager" in native)
        self.assertTrue("native style" in native)
        self.assertTrue("in-feed" in native)
        self.assertTrue("fluid" in read(REF_DIR / "frameworks.md"))

    def test_the_rewarded_row_uses_the_rewarded_format(self):
        rewarded = self.rows()[5]
        self.assertTrue("rewarded" in rewarded.lower())
        self.assertFalse("interstitial" in rewarded.lower(), "the rewarded row points at the interstitial")

    def test_the_rewarded_call_site_is_wired_to_the_granted_event(self):
        self.assertTrue("A rewarded trigger calls the rewarded path and nothing else" in read(SKILL))
        self.assertTrue("granted event" in read(REF_DIR / "frameworks.md"))
        self.assertTrue("rewardedSlotGranted" in example("admanager_route.js"))


class LoaderTest(unittest.TestCase):
    def test_the_core_creates_no_script(self):
        core = example("ads_core.js")
        self.assertFalse("createElement" in core, "the core creates a DOM node: the route owns its tag")
        self.assertTrue("state.route.loadTag()" in core)

    def test_each_route_creates_its_own_tags(self):
        self.assertEqual(example("adsense_route.js").count("document.head.appendChild"), 1)
        self.assertEqual(example("admanager_route.js").count("document.head.appendChild"), 1)
        self.assertEqual(example("ezoic_route.js").count("document.head.appendChild"), 1)
        self.assertEqual(example("aps_bids.js").count("document.head.appendChild"), 2)

    def test_a_framework_never_creates_a_tag(self):
        for name in ("react_ads.jsx", "next_ads.jsx", "html_ads.html"):
            self.assertFalse("appendChild" in example(name), name)
        self.assertTrue("adsCore.loadTag()" in example("next_ads.jsx"))

    def test_the_skill_states_the_rule(self):
        self.assertTrue("The vendor tag loads once" in read(SKILL))


class ConsentGateTest(unittest.TestCase):
    def test_the_gate_is_checked_before_a_slot_is_defined(self):
        core = example("ads_core.js")
        define = core[core.index("export function define("):core.index("export function destroy(")]
        self.assertTrue("if (!gate.open())" in define and "pending: true" in define, "an early request is dropped")

    def test_no_request_before_consent_is_stated(self):
        self.assertTrue("No ad request before consent resolves" in read(SKILL))
        self.assertTrue("No ad request before consent resolves" in read(REF_DIR / "consent.md"))

    def test_the_hold_back_pair_is_named(self):
        body = read(REF_DIR / "consent.md")
        self.assertTrue("disableInitialLoad" in body and "refresh" in body)


class CleanupTest(unittest.TestCase):
    def test_the_react_example_cleans_up(self):
        body = example("react_ads.jsx")
        self.assertTrue("useEffect" in body)
        self.assertTrue("stop();" in body and "adsCore.destroy(placement)" in body, "the cleanup leaks the slot or the subscription")
        self.assertTrue("Development builds run this twice" in body)

    def test_the_core_destroys_a_slot(self):
        core = example("ads_core.js")
        self.assertTrue("export function destroy(" in core)
        self.assertTrue("export function destroyAll(" in core)
        self.assertTrue("gt.destroySlots([doomed])" in example("admanager_route.js"))

    def test_the_route_change_rule_is_stated(self):
        self.assertTrue("Route change" in read(REF_DIR / "frameworks.md"))
        self.assertTrue("Slots are destroyed when their page unmounts" in read(SKILL))


class LayoutTest(unittest.TestCase):
    def test_every_example_reserves_the_height(self):
        self.assertTrue("minHeight: 'var(--ad-slot-height)'" in example("react_ads.jsx"))
        self.assertTrue("minHeight: 'var(--ad-slot-height)'" in example("next_ads.jsx"))
        self.assertTrue("min-height: var(--ad-slot-height, 0)" in example("html_ads.html"))

    def test_the_rule_is_stated(self):
        self.assertTrue("a slot reserves its height before the ad fills" in read(SKILL).lower())
        self.assertTrue("Reserve the height before the ad fills" in read(REF_DIR / "frameworks.md"))


class FrameworkRuleTest(unittest.TestCase):
    def test_next_rules(self):
        body = example("next_ads.jsx")
        self.assertTrue(body.startswith("// The one Next.js example"))
        self.assertTrue("'use client'" in body)
        self.assertFalse("from 'next/script'" in body, "the route owns the tag, not the app")
        self.assertTrue("adsCore.loadTag()" in body)
        self.assertTrue("markTagReady" in read(REF_DIR / "frameworks.md"))

    def test_react_rules(self):
        body = example("react_ads.jsx")
        self.assertTrue("Google ships no React package" in body)
        self.assertTrue("during render" in read(REF_DIR / "frameworks.md"))

    def test_html_rules(self):
        body = example("html_ads.html")
        self.assertEqual(body.count("ads_core.js"), 1)
        self.assertEqual(body.count("adsense_route.js"), 1)
        self.assertTrue("id=\"ad-slot-article-end\"" in body)
        self.assertTrue("adsCore.setConsent(true)" in body)

    def test_the_whole_example_set_is_there(self):
        names = sorted(p.name for p in EXAMPLES.iterdir())
        self.assertEqual(names, ["admanager_route.js", "ads_block_detect.js", "ads_core.js", "ads_diag.js", "ads_gate.js",
                                 "ads_show.js", "adsense_route.js", "aps_bids.js", "ezoic_route.js",
                                 "house_route.js", "html_ads.html", "next_ads.jsx", "react_ads.jsx"])

if __name__ == "__main__":
    unittest.main()
