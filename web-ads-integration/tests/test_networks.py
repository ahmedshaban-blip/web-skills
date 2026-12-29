"""The route table, the format matrix, and the claims that must carry a source."""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"
REF_DIR = SKILL_DIR / "references"
NETWORKS = REF_DIR / "networks.md"
MEDIATION = REF_DIR / "mediation.md"
EXAMPLES = SKILL_DIR / "examples"


def read(path):
    return path.read_text(encoding="utf-8")


def table(body, heading):
    lines = body.split(heading)[1].splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("|"))
    block = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        block.append(line)
    return "\n".join(block)


def rows(block):
    return [line for line in block.splitlines() if line.startswith("| ") and "---" not in line][1:]


class RouteTableTest(unittest.TestCase):
    def test_every_route_is_listed_with_its_file_and_its_source(self):
        body = read(NETWORKS)
        for name in ("admanager_route.js", "adsense_route.js", "ezoic_route.js", "house_route.js", "aps_bids.js"):
            self.assertIn(name, body, "networks.md is missing %s" % name)
        for row in rows(table(body, "## The question")):
            self.assertTrue("https://" in row or "prerequisites.md" in row,
                            "a route row carries no source: %s" % row[:60])
            self.assertTrue((EXAMPLES / re.search(r"`examples/([\w.]+)`", row).group(1)).exists())

    def test_a_bid_source_is_not_a_route(self):
        self.assertTrue("A route fills a slot. A bid source does not" in read(NETWORKS))


class FormatMatrixTest(unittest.TestCase):
    def matrix(self):
        return rows(table(read(NETWORKS), "## The formats that exist on web"))

    def test_every_format_the_core_knows_is_in_the_matrix(self):
        core = read(EXAMPLES / "ads_core.js")
        known = re.findall(r"'([a-z]+)'", re.search(r"export const FORMATS = \[(.+?)\];", core, re.S).group(1))
        listed = [row.split("|")[1].replace("-", "").strip() for row in self.matrix()]
        for fmt in known:
            self.assertTrue(any(fmt in cell for cell in listed), "the matrix has no row for %s" % fmt)

    def test_every_format_row_carries_its_source(self):
        for row in self.matrix():
            self.assertIn("https://", row, "no source on: %s" % row[:70])

    def test_native_is_a_web_format_on_both_google_routes(self):
        native = [row for row in self.matrix() if row.startswith("| native")][0]
        self.assertIn("yes", native.split("|")[2])
        self.assertIn("yes", native.split("|")[3])
        body = read(NETWORKS)
        self.assertTrue("Native is real on web" in body)

    def test_app_open_is_an_app_format_and_not_a_web_one(self):
        body = read(NETWORKS)
        self.assertTrue("App Open is an app format" in body)
        core = read(EXAMPLES / "ads_core.js")
        self.assertFalse("appOpen" in core or "app_open" in core)
        self.assertFalse("App Open" in read(SKILL).replace("App Open is an app format with no web equivalent", ""))

    def test_no_format_is_restricted_because_a_network_lacks_it(self):
        body = read(NETWORKS)
        self.assertTrue("A format is the route's limit, not the network's" in read(SKILL))
        self.assertTrue("never in the network" in body)


class ShapesTest(unittest.TestCase):
    def test_the_three_shapes_are_named_with_their_cost(self):
        body = read(NETWORKS)
        for shape in ("One route", "One mediator, other networks inside it",
                      "Separate routes for separate sites"):
            self.assertTrue(shape in body, "missing shape: %s" % shape)
        self.assertTrue("Recommend the mediator when there is more than one network" in body)

    def test_two_routes_on_one_page_is_a_defect(self):
        self.assertTrue("Two routes on one page is a defect" in read(NETWORKS))
        self.assertTrue("two auctions" in read(SKILL))
        self.assertTrue("one route only" in read(EXAMPLES / "ads_core.js"))

    def test_a_wrapper_is_a_second_auction(self):
        self.assertTrue("A wrapper is a second auction" in read(NETWORKS))
        self.assertTrue("A client-side wrapper is a different animal" in read(MEDIATION))


class MediationTest(unittest.TestCase):
    def test_open_bidding_is_the_mediation_path(self):
        body = read(MEDIATION)
        self.assertTrue("Open Bidding" in body)
        self.assertTrue("no additional technical integration" in body)
        self.assertTrue("yield group" in body)
        self.assertTrue("ads.txt" in body)
        self.assertTrue("contract" in body)

    def test_the_skill_points_at_it(self):
        self.assertTrue("mediation.md" in read(SKILL))
        self.assertTrue("Open Bidding" in read(SKILL))


class HonestClaimTest(unittest.TestCase):
    def test_the_managed_networks_ship_no_code_and_say_why(self):
        body = read(NETWORKS)
        for name in ("Mediavine", "Raptive"):
            self.assertIn(name, body)
        self.assertTrue("they take the ad stack over" in body)
        self.assertTrue("never quote one from here" in body)

    def test_the_demand_partners_arrive_through_the_mediator(self):
        body = read(NETWORKS)
        for name in ("Criteo", "Index Exchange", "OpenX", "PubMatic", "Sovrn"):
            self.assertIn(name, body)
        self.assertTrue("server-side into an ad server" in body)

    def test_a_beta_route_is_labelled(self):
        self.assertTrue("beta" in read(NETWORKS))
        self.assertTrue("beta" in read(REF_DIR / "prerequisites.md"))
        self.assertTrue("beta" in read(REF_DIR / "versions.md"))

    def test_fill_is_not_promised(self):
        self.assertTrue("The skill guarantees code, not fill" in read(NETWORKS))
        self.assertTrue("Fill is not promised" in read(SKILL))

    def test_extending_the_skill_has_a_fixed_shape(self):
        body = read(NETWORKS)
        self.assertTrue("Extending this skill with another network" in body)
        self.assertTrue("One file in `examples/`" in body)


if __name__ == "__main__":
    unittest.main()
