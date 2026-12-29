"""Validate YAML frontmatter for every skill in this repository."""

import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


class RepositoryFrontmatterTest(unittest.TestCase):
    def test_every_skill_frontmatter_is_valid_yaml(self):
        skills = sorted(REPO_ROOT.rglob("SKILL.md"))
        self.assertTrue(skills, "No SKILL.md files found")

        for skill in skills:
            with self.subTest(path=skill.relative_to(REPO_ROOT)):
                lines = skill.read_text(encoding="utf-8").splitlines()
                self.assertTrue(lines and lines[0] == "---", "Missing opening frontmatter delimiter")
                try:
                    end = lines.index("---", 1)
                except ValueError:
                    self.fail("Missing closing frontmatter delimiter")

                fields = yaml.safe_load("\n".join(lines[1:end]))
                self.assertIsInstance(fields, dict, "Frontmatter must be a YAML mapping")
                for key in ("name", "description"):
                    value = fields.get(key)
                    self.assertIsInstance(value, str, "%s must be a string" % key)
                    self.assertTrue(value.strip(), "%s must be non-empty" % key)


if __name__ == "__main__":
    unittest.main()
