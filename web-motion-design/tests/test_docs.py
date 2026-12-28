"""Consistency tests for the skill's own documentation. Standard library only."""

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
REF = ROOT / "references"

CORE = {"design-system.md", "motion.md", "performance.md", "toolkit.md", "checklist.md"}
AREAS = {
    "navigation.md": "A", "overlays.md": "B", "scroll.md": "C", "gestures.md": "D",
    "reveals.md": "E", "media.md": "F", "data-display.md": "G", "brand-reveal.md": "H",
    "desktop.md": "I", "feedback.md": "J", "principles.md": "K", "technique.md": "L",
    "accessibility.md": "M", "systems.md": "N", "method.md": "O",
}
SECTIONS = ["## Contents", "## 1. Decision table", "## 2. Rules", "## 3. Code", "## 4. Never", "## 5. Scope"]

FORBIDDEN = [
    "flutter", ".dart", "AnimationController", "MediaQuery", "ThemeExtension",
    "setState", "Cubit", "SingleTickerProviderStateMixin", "TickerProvider",
    "instinct", "web-hillclimb", "flutter-motion-design", "flutter-pilot",
    "web-pilot", "web-ui-screenshot",
]


def read(path):
    return path.read_text(encoding="utf-8")


def all_markdown():
    return sorted(ROOT.glob("*.md")) + sorted(REF.glob("*.md"))


def rows(path):
    return re.findall(r"^\| \*\*(.+?)\*\* \|", read(path), re.M)


class EntryPoint(unittest.TestCase):
    def setUp(self):
        self.text = read(ROOT / "SKILL.md")

    def test_frontmatter(self):
        self.assertTrue(self.text.startswith("---\nname: web-motion-design\n"))
        description = re.search(r"^description: (.+)$", self.text, re.M).group(1)
        self.assertLess(len(description), 1024)

    def test_description_names_the_stacks(self):
        description = re.search(r"^description: (.+)$", self.text, re.M).group(1)
        for word in ("React", "Next.js", "HTML/CSS/JS"):
            self.assertIn(word, description)

    def test_every_reference_is_listed(self):
        for name in sorted(p.name for p in REF.glob("*.md")):
            self.assertIn(f"references/{name}", self.text, name)

    def test_no_reference_is_missing(self):
        for name in re.findall(r"references/([\w.-]+\.md)", self.text):
            self.assertTrue((REF / name).exists(), name)


class ReferenceFiles(unittest.TestCase):
    def test_area_files_have_every_section(self):
        for name in AREAS:
            text = read(REF / name)
            for section in SECTIONS:
                self.assertIn(section, text, f"{name} is missing {section}")

    def test_core_files_exist(self):
        for name in CORE:
            self.assertTrue((REF / name).exists(), name)

    def test_every_file_mentions_reduced_motion(self):
        for path in all_markdown():
            self.assertRegex(read(path).lower(), r"reduced.motion", path.name)

    def test_links_resolve(self):
        for path in all_markdown():
            for name in re.findall(r"references/([\w.-]+\.md)", read(path)):
                self.assertTrue((REF / name).exists(), f"{path.name} -> {name}")

    def test_row_names_are_unique_per_file(self):
        for name in AREAS:
            found = rows(REF / name)
            self.assertEqual(len(found), len(set(found)), name)
            self.assertGreaterEqual(len(found), 6, name)


class Coverage(unittest.TestCase):
    def test_every_row_is_mapped(self):
        mapped = []
        for name in AREAS:
            mapped.extend(rows(REF / name))
        listed = re.findall(r"^\| \*\*([A-Z]\d+)\*\* \| (.+?) \| `references/([\w.-]+\.md)` \| `(.+?)` \|$",
                            read(REF / "coverage.md"), re.M)
        self.assertEqual(len(listed), len(mapped), "coverage.md and the reference files disagree on the row count")
        for (_, interaction, file, row), expected in zip(listed, mapped):
            self.assertEqual(row, expected)
            self.assertEqual(interaction, expected)
            self.assertIn(file, AREAS)

    def test_ids_are_sequential_and_unique(self):
        ids = re.findall(r"^\| \*\*([A-Z])(\d+)\*\* \|", read(REF / "coverage.md"), re.M)
        self.assertEqual(len(ids), len(set(ids)))
        for letter in AREAS.values():
            numbers = [int(n) for l, n in ids if l == letter]
            self.assertEqual(numbers, list(range(1, len(numbers) + 1)), letter)

    def test_coverage_has_no_timings(self):
        text = read(REF / "coverage.md")
        self.assertNotRegex(text, r"\b\d+\s?ms\b")


class ModeNumbers(unittest.TestCase):
    def setUp(self):
        self.skill = read(ROOT / "SKILL.md")
        self.motion = read(REF / "motion.md")

    def test_enter_exit_match(self):
        for value in ("250 / 200 ms", "600 / 400 ms", "950 / 500 ms"):
            self.assertIn(value, self.skill)
        for value in ("--motion-enter: 250ms", "--motion-enter: 600ms", "--motion-enter: 950ms",
                      "--motion-exit: 200ms", "--motion-exit: 400ms", "--motion-exit: 500ms"):
            self.assertIn(value, self.motion)

    def test_distance_matches(self):
        for value in ("--motion-distance: 8px", "--motion-distance: 16px", "--motion-distance: 26px"):
            self.assertIn(value, self.motion)

    def test_stagger_matches(self):
        self.assertIn("--motion-stagger: 0ms", self.motion)
        self.assertIn("--motion-stagger: 35ms", self.motion)
        self.assertIn("--motion-stagger: 55ms", self.motion)

    def test_reduced_motion_uses_one_millisecond(self):
        self.assertIn("--motion-enter: 1ms", self.motion)


class Standalone(unittest.TestCase):
    def test_no_other_stack_or_skill(self):
        for path in all_markdown():
            text = read(path).lower()
            for word in FORBIDDEN:
                self.assertNotIn(word.lower(), text, f"{path.name} mentions {word}")

    def test_no_toolkit_is_silently_dropped(self):
        toolkit = read(REF / "toolkit.md")
        for tool in ("CSS transition", "keyframes", "View Transitions", "Web Animations API",
                     "Framer Motion", "GSAP"):
            self.assertIn(tool, toolkit)


if __name__ == "__main__":
    unittest.main()
