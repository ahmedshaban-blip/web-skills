"""The case catalogue: ids, tags, shape, and the coverage floor.

The floor is the point of this file. Every domain the user named has to exist as
a case, and every case has to say how it is detected and what proves it, so a
later edit cannot quietly turn the audit back into a checklist of headings.
"""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
REF_DIR = SKILL_DIR / "references"
SCRIPT = SKILL_DIR / "scripts" / "perf_rules.py"
ROW = re.compile(r"^\| ([A-Z]{1,2}\d{1,2}) \| ([a-z +]+?) \| (.+?) \| (.+?) \| (.+?) \|$")
TAGS = {"page", "site", "next", "react", "html"}
RANGES = {"N": 9, "L": 10, "V": 7, "J": 12, "F": 13, "I": 9, "C": 9, "R": 12, "M": 8,
          "A": 12, "K": 9, "T": 8, "P": 6, "B": 10, "X": 9}
FLOOR = {
    "A1": "waterfall", "A2": "more than once", "A3": "per row", "A4": "poll",
    "A5": "batching", "A6": "per-host", "A7": "server", "A8": "cancel",
    "A9": "payload", "A10": "token", "A11": "refetch", "A12": "after the client boots",
    "R1": "long task", "R2": "forced", "R3": "compositor", "R4": "re-render",
    "R5": "node count", "R6": "parse", "R7": "scroll", "R8": "interaction",
    "R9": "layout shift", "R10": "list", "R11": "keystroke", "R12": "embed",
    "M1": "listener", "M2": "interval", "M3": "observer", "M4": "detached",
    "M5": "cache", "M6": "cleanup", "M7": "socket", "M8": "heap",
    "N8": "cookie", "N3": "compressed", "N5": "redirect", "N6": "resource hint",
    "L10": "banner", "K4": "service worker", "K5": "back-forward", "K6": "api",
    "F2": "strategy", "F7": "prefetch", "F9": "context", "B2": "source map",
    "B7": "cold", "B9": "field measurement", "B8": "strategy", "C6": "arabic",
    "J4": "copies", "J7": "hydrat", "T6": "ad", "V5": "official",
}


def rows():
    for page in sorted(REF_DIR.glob("*.md")):
        for line in page.read_text(encoding="utf-8").splitlines():
            hit = ROW.match(line)
            if hit:
                yield page.name, hit.groups()


def cases():
    return {row[0]: row for _, row in rows()}


class CatalogueTest(unittest.TestCase):
    def test_ids_are_unique_across_the_domains(self):
        seen = {}
        for page, row in rows():
            self.assertNotIn(row[0], seen,
                             "%s repeats in %s and %s" % (row[0], seen.get(row[0]), page))
            seen[row[0]] = page

    def test_every_case_has_five_filled_columns(self):
        for page, row in rows():
            for column in row:
                self.assertTrue(column.strip(), "%s has an empty column in %s" % (row[0], page))

    def test_every_case_carries_a_known_tag(self):
        for page, row in rows():
            tags = set(row[1].split())
            self.assertTrue(tags <= TAGS, "%s has an unknown tag in %s: %s" % (row[0], page, row[1]))

    def test_every_range_is_complete(self):
        present = {row[0] for _, row in rows()}
        for prefix, count in RANGES.items():
            expected = {"%s%d" % (prefix, n) for n in range(1, count + 1)}
            self.assertEqual(expected - present, set(), "%s cases are missing" % prefix)
            extra = {cid for cid in present if re.fullmatch(r"%s\d+" % prefix, cid)} - expected
            self.assertEqual(extra, set(), "%s has ids outside its range" % prefix)


class FloorTest(unittest.TestCase):
    def test_every_named_domain_exists_with_the_right_subject(self):
        catalogue = cases()
        for case_id, keyword in FLOOR.items():
            self.assertIn(case_id, catalogue, "%s is missing" % case_id)
            text = " ".join(catalogue[case_id]).lower()
            self.assertIn(keyword, text, "%s does not cover '%s'" % (case_id, keyword))

    def test_every_signal_points_at_a_real_case(self):
        present = {row[0] for _, row in rows()}
        body = SCRIPT.read_text(encoding="utf-8")
        for case_id in set(re.findall(r'"([A-Z]{1,2}\d{1,2})"', body)):
            self.assertIn(case_id, present, "the script signals %s, which no case defines" % case_id)

    def test_every_case_says_how_to_detect_it_and_what_proves_it(self):
        for page, row in rows():
            self.assertGreater(len(row[3].split()), 4, "%s detection is too thin" % row[0])
            self.assertGreater(len(row[4].split()), 4, "%s proof is too thin" % row[0])


if __name__ == "__main__":
    unittest.main()
