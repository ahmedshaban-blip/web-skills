"""The three fixes made while running this skill on a real project. Standard library only."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ai_slop_detector  # noqa: E402
import css_declarations  # noqa: E402
import design_system_validator  # noqa: E402

SHELL = (
    '<!doctype html><html><head><title>T</title></head><body>'
    '<div id="root"></div><script type="module" src="/assets/index.js"></script></body></html>'
)

PAGE = (
    '<!doctype html><html><body><header><h1>Today at the bakery</h1></header>'
    '<main><p>Three tasks left before the ovens come on at four.</p>'
    '<button>Add a task</button></main></body></html>'
)


class TokenFileFromCss(unittest.TestCase):
    def test_custom_properties_are_read_into_categories(self):
        directory = pathlib.Path(__file__).parent / "_tmp"
        directory.mkdir(exist_ok=True)
        path = directory / "tokens.css"
        path.write_text(
            ":root { --color-paper: #f7f5f1; --space-2: 8px; --radius-md: 10px;"
            " --motion-enter: 950ms; --ease-out: cubic-bezier(0.22, 1, 0.36, 1); }",
            encoding="utf-8",
        )
        tokens = css_declarations.load_tokens(str(path))
        self.assertIn("#f7f5f1", tokens["colors"])
        self.assertIn("8px", tokens["spacing"])
        self.assertIn("10px", tokens["border_radii"])
        self.assertIn("950ms", tokens["transitions"])
        path.unlink()
        directory.rmdir()


class ReducedMotionIsNotAViolation(unittest.TestCase):
    CSS = (
        ":root { --color-ink: #17181a; }\n"
        ".card { color: #17181a; }\n"
        "@media (prefers-reduced-motion: reduce) {\n"
        "  *, *::before, *::after { animation-duration: 1ms !important;"
        " transition-duration: 1ms !important; }\n"
        "}\n"
    )

    def test_the_gate_block_is_stripped(self):
        stripped = design_system_validator.strip_reduced_motion(self.CSS)
        self.assertNotIn("1ms", stripped)
        self.assertIn(".card", stripped)

    def test_a_stylesheet_that_does_the_work_still_passes(self):
        tokens = {"colors": {"#17181a"}, "transitions": {"950ms"}}
        result = design_system_validator.validate_css([("app.css", self.CSS)], tokens)
        values = [violation["value"] for violation in result["violations"]]
        self.assertNotIn("1ms", values)


class ShellIsNotAuditable(unittest.TestCase):
    def test_a_mount_element_is_not_content(self):
        self.assertFalse(ai_slop_detector.has_rendered_content(SHELL))
        self.assertTrue(ai_slop_detector.has_rendered_content(PAGE))

    def test_a_shell_gets_no_grade(self):
        report = ai_slop_detector.analyze(SHELL, "", 0.5)
        self.assertIs(report["auditable"], False)
        self.assertEqual(report["grade"], "n/a")
        self.assertIn("no rendered content", report["reason"])

    def test_a_real_page_still_gets_a_grade(self):
        report = ai_slop_detector.analyze(PAGE, "", 0.5)
        self.assertNotEqual(report["grade"], "n/a")
        self.assertTrue(report.get("auditable", True))


if __name__ == "__main__":
    unittest.main()
