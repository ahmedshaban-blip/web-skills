"""Structural checks for the web-ads-integration skill: frontmatter, links,
routing costs, and the house rules every file in the repo follows."""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = SKILL_DIR / "SKILL.md"
REF_DIR = SKILL_DIR / "references"
REFERENCES = sorted(REF_DIR.glob("*.md"))
MARKDOWN = [SKILL] + REFERENCES
BANNED = [
    "delve", "leverage", "seamless", "robust", "comprehensive", "holistic",
    "streamline", "empower", "utilize", "groundbreaking", "underscore",
]
DASHES = ["\u2014", "\u2013"]
MAX_LINES = 150
SIZE = re.compile(r"\d+\s*(mb|mib|kb|kib|gb|gib|px|percent)\b|\d+\s*%", re.I)
COST = re.compile(r"\[([\w.-]+\.md)\]\(references/[\w.-]+\.md\)[^|]*\|[^|]*\|\s*about ([\d.]+)k")
TOTAL = re.compile(r"All \w+ are about ([\d.]+)k tokens")
TYPICAL = re.compile(r"typical run loads.{0,200}?about ([\d.]+)k tokens")
LINK = re.compile(r"\]\(([^)\s]+)\)")


def read(path):
    return path.read_text(encoding="utf-8")


def tokens(path):
    return round(len(read(path).split()) * 4 / 3)


def frontmatter(text):
    if not text.startswith("---\n"):
        raise AssertionError("SKILL.md does not open with a frontmatter block")
    end = text.index("\n---\n", 4)
    fields = {}
    for line in text[4:end].splitlines():
        if line and not line.startswith(" ") and ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


class FrontmatterTest(unittest.TestCase):
    def test_name_and_description(self):
        fields = frontmatter(read(SKILL))
        self.assertEqual(fields.get("name"), SKILL_DIR.name)
        self.assertGreater(len(fields.get("description", "")), 200)
        self.assertLessEqual(len(fields["description"]), 1024)
        self.assertIn("Use when", fields["description"])


class RoutingTest(unittest.TestCase):
    def test_every_relative_link_resolves(self):
        for page in MARKDOWN:
            for target in LINK.findall(read(page)):
                if "://" in target or target.startswith("#"):
                    continue
                path = (page.parent / target.split("#")[0]).resolve()
                self.assertTrue(path.exists(), "%s -> %s" % (page.name, target))

    def test_every_reference_is_reachable_and_says_when(self):
        skill = read(SKILL)
        for page in REFERENCES:
            self.assertIn(page.name, skill, "%s is not linked from SKILL.md" % page.name)
            self.assertTrue(read(page).startswith("# "), page.name)
            self.assertIn("Read this when", read(page), page.name)

    def test_stated_token_costs_match_the_files(self):
        rows = COST.findall(read(SKILL))
        self.assertEqual(len(rows), len(REFERENCES), "every reference needs a cost row")
        for name, stated in rows:
            actual = tokens(REF_DIR / name)
            self.assertLessEqual(
                abs(float(stated) * 1000 - actual) / actual, 0.20,
                "%s is stated as %sk but measures %d tokens" % (name, stated, actual),
            )

    def test_stated_total_matches_the_sum(self):
        stated = float(TOTAL.search(read(SKILL)).group(1)) * 1000
        actual = sum(tokens(page) for page in REFERENCES)
        self.assertLessEqual(abs(stated - actual) / actual, 0.20, "%d vs %d" % (stated, actual))

    def test_stated_typical_run_matches_what_it_loads(self):
        stated = float(TYPICAL.search(read(SKILL)).group(1)) * 1000
        actual = (tokens(SKILL) + tokens(REF_DIR / "networks.md")
                  + tokens(REF_DIR / "architecture.md")
                  + tokens(REF_DIR / "frameworks.md") + tokens(REF_DIR / "no-show.md")
                  + tokens(REF_DIR / "report.md"))
        self.assertLessEqual(abs(stated - actual) / actual, 0.20, "%d vs %d" % (stated, actual))


class HouseRulesTest(unittest.TestCase):
    def test_no_file_over_the_limit(self):
        for page in SKILL_DIR.rglob("*"):
            if page.is_file() and page.suffix in {".md", ".py", ".yaml", ".yml", ".js", ".jsx", ".mjs", ".html"}:
                lines = read(page).splitlines()
                self.assertLessEqual(len(lines), MAX_LINES, "%s is %d lines" % (page.name, len(lines)))

    def test_no_size_numbers(self):
        for page in MARKDOWN:
            for line in read(page).splitlines():
                self.assertIsNone(SIZE.search(line), "%s states a size: %s" % (page.name, line[:90]))

    def test_no_emdashes_and_no_filler(self):
        for page in MARKDOWN + [SKILL_DIR / "agents" / "openai.yaml"]:
            body = read(page)
            lowered = body.lower()
            for dash in DASHES:
                self.assertNotIn(dash, body, "%s uses a dash this repo does not use" % page.name)
            for word in BANNED:
                self.assertNotIn(word, lowered, "%s uses '%s'" % (page.name, word))

    def test_agent_manifest_is_complete(self):
        manifest = read(SKILL_DIR / "agents" / "openai.yaml")
        for key in ("display_name", "short_description", "default_prompt"):
            self.assertIn(key + ":", manifest)


if __name__ == "__main__":
    unittest.main()
