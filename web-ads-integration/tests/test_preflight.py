"""The pre-flight: a site built from the examples passes, and a broken one does not."""

import json
import shutil
import subprocess
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
EXAMPLES = SKILL_DIR / "examples"
SCRIPT = SKILL_DIR / "scripts" / "preflight.py"
CORE = ["ads_core.js", "ads_diag.js", "ads_gate.js", "ads_show.js"]


def run(root, *extra):
    out = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *extra],
                         capture_output=True, text=True)
    return out.returncode, out.stdout


def site():
    """A site built the way the skill builds one: the core, one route, one adapter."""
    root = Path(tempfile.mkdtemp(prefix="ads-preflight-"))
    ads = root / "src" / "ads"
    ads.mkdir(parents=True)
    for name in CORE + ["admanager_route.js", "react_ads.jsx"]:
        shutil.copy(EXAMPLES / name, ads / name)
    (root / "public").mkdir()
    (root / "public" / "ads.txt").write_text("google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n")
    (ads / "page.jsx").write_text(
        "import './admanager_route.js';\n"
        "import { adsCore } from './ads_core.js';\n"
        "window.onConsentResolved = () => { adsCore.loadTag(); adsCore.setConsent(true); };\n")
    return root


def results(stdout):
    found = {}
    for line in stdout.splitlines():
        parts = [part.strip() for part in line.split(" | ")]
        if len(parts) >= 2 and parts[1] in ("PASS", "FAIL", "WARN"):
            found[parts[0]] = parts[1]
    return found


class PassingSiteTest(unittest.TestCase):
    def test_a_site_built_from_the_examples_passes(self):
        code, stdout = run(site())
        self.assertEqual(code, 0, stdout)
        self.assertEqual([case for case, result in results(stdout).items() if result == "FAIL"], [])
        self.assertIn("0 of", stdout)

    def test_the_json_output_carries_every_case(self):
        root = site()
        code, stdout = run(root, "--json")
        self.assertEqual(code, 0)
        data = json.loads(stdout)
        self.assertEqual(data["failed"], 0)
        self.assertTrue(all("source" in row and "case" in row for row in data["rows"]))

    def test_one_case_can_be_asked_for(self):
        code, stdout = run(site(), "--only", "A7")
        self.assertEqual(code, 0)
        self.assertEqual(list(results(stdout)), ["A7"])


class BrokenSiteTest(unittest.TestCase):
    def test_each_prevention_is_caught_when_it_is_removed(self):
        root = site()
        ads = root / "src" / "ads"
        (root / "public" / "ads.txt").unlink()
        slot = ads / "react_ads.jsx"
        slot.write_text(slot.read_text().replace("minHeight: 'var(--ad-slot-height)', overflow: 'hidden'", "overflow: 'hidden'"))
        slot.write_text(slot.read_text() + "\n// data-adtest is not in Google's docs\nimport './adsense_route.js';\n")
        (ads / "embed.html").write_text('<style>.ad-slot { display: none; }</style>\n<iframe sandbox="allow-popups"></iframe>\n')
        code, stdout = run(root)
        self.assertEqual(code, 1)
        found = results(stdout)
        for case in ("A7", "A7b", "B6", "C3", "G2", "G5"):
            self.assertEqual(found.get(case), "FAIL", "%s was not caught:\n%s" % (case, stdout))

    def test_a_placeholder_id_is_caught(self):
        root = site()
        (root / "src" / "ads" / "config.js").write_text("export const CLIENT = 'ca-pub-0000000000000000';\n")
        code, stdout = run(root)
        self.assertEqual(code, 1)
        self.assertEqual(results(stdout)["B1"], "FAIL")

    def test_a_csp_without_cross_domain_rendering_is_caught(self):
        root = site()
        route = root / "src" / "ads" / "admanager_route.js"
        route.write_text(route.read_text().replace("gt.setConfig({ safeFrame: { forceSafeFrame: true } });", "gt.setConfig({});"))
        (root / "next.config.js").write_text(
            "module.exports = { headers: async () => [{ source: '/(.*)', headers: "
            "[{ key: 'Content-Security-Policy', value: \"script-src 'self'\" }] }] };\n")
        code, stdout = run(root)
        self.assertEqual(code, 1)
        self.assertEqual(results(stdout)["G1"], "FAIL")

    def test_ad_code_that_catches_nothing_is_caught(self):
        root = site()
        (root / "src" / "ads" / "page.jsx").unlink()
        (root / "src" / "ads" / "react_ads.jsx").write_text(
            "import { adsCore } from './ads_core.js';\n"
            "export function Slot({ placement }) {\n"
            "  adsCore.define(placement, 'display', document.body);\n"
            "  return null;\n"
            "}\n")
        code, stdout = run(root)
        self.assertEqual(code, 1)
        self.assertEqual(results(stdout)["L2"], "FAIL")

    def test_a_second_way_to_reach_the_app_is_caught(self):
        root = site()
        (root / "src" / "ads" / "client.js").write_text("export const ads = () => AdCore.instance;\n")
        code, stdout = run(root)
        self.assertEqual(code, 1)
        self.assertEqual(results(stdout)["L1"], "FAIL")

    def test_a_route_that_never_mentions_readiness_is_caught(self):
        root = site()
        slot = root / "src" / "ads" / "react_ads.jsx"
        slot.write_text(slot.read_text().replace("adsCore.onReady(build)", "undefined"))
        code, stdout = run(root)
        self.assertEqual(code, 1)
        self.assertEqual(results(stdout)["A2"], "FAIL")


if __name__ == "__main__":
    unittest.main()


class TheExamplesPassTheirOwnPreflight(unittest.TestCase):
    """A route file owns its tag, and a comment is not a slot."""

    def test_a_route_file_may_call_the_vendor_api(self):
        code, out = run(site())
        self.assertNotIn("A4 | FAIL", out)

    def test_a_comment_does_not_start_the_rebuild_case(self):
        root = Path(tempfile.mkdtemp(prefix="ads-comment-"))
        ads = root / "src" / "ads"
        ads.mkdir(parents=True)
        for name in CORE + ["adsense_route.js"]:
            shutil.copy(EXAMPLES / name, ads / name)
        # The route's own capability note names both formats without declaring a slot.
        with (ads / "adsense_route.js").open("a", encoding="utf-8") as handle:
            handle.write("\n// AdSense has no interstitial and no rewarded format.\n")
        code, out = run(root)
        self.assertNotIn("A5 | FAIL", out)

    def test_a_declared_interstitial_still_runs_the_case(self):
        root = Path(tempfile.mkdtemp(prefix="ads-slot-"))
        ads = root / "src" / "ads"
        ads.mkdir(parents=True)
        for name in CORE + ["adsense_route.js"]:
            shutil.copy(EXAMPLES / name, ads / name)
        with (ads / "slots.js").open("w", encoding="utf-8") as handle:
            handle.write("export const slots = [{ id: 'promo', format: 'interstitial' }];\n")
        code, out = run(root)
        self.assertIn("A5 | FAIL", out)

    def test_a_site_with_no_ads_is_not_pre_flighted(self):
        root = Path(tempfile.mkdtemp(prefix="ads-empty-"))
        (root / "src").mkdir()
        (root / "src" / "App.jsx").write_text("export default function App() { return null }\n", encoding="utf-8")
        code, out = run(root)
        self.assertEqual(code, 0)
        self.assertIn("NOT RUN", out)
        self.assertNotIn("FAIL", out)
