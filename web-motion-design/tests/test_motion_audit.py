"""Tests for scripts/motion_audit.py. Standard library only."""

import contextlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import motion_audit  # noqa: E402

GOOD = str(ROOT / "tests" / "fixtures" / "good")
BAD = str(ROOT / "tests" / "fixtures" / "bad")


def run(args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = motion_audit.main(args)
    return code, out.getvalue()


class GoodProject(unittest.TestCase):
    def test_no_findings(self):
        code, out = run([GOOD, "--strict", "--json"])
        payload = json.loads(out)
        self.assertEqual(payload["results"], [])
        self.assertEqual(payload["summary"]["findings"], 0)
        self.assertEqual(code, 0)

    def test_reduced_motion_detected(self):
        _, out = run([GOOD, "--json"])
        self.assertTrue(json.loads(out)["summary"]["reduced_motion_handled"])


class BadProject(unittest.TestCase):
    def setUp(self):
        code, out = run([BAD, "--strict", "--json"])
        self.code = code
        self.payload = json.loads(out)
        self.rules = {f["rule"] for f in self.payload["results"]}

    def test_strict_fails(self):
        self.assertEqual(self.code, 1)

    def test_finds_every_high_rule(self):
        for rule in ("transition-all", "layout-property", "smooth-scroll", "outline-none", "no-reduced-motion"):
            self.assertIn(rule, self.rules)

    def test_finds_the_cheap_ones_too(self):
        for rule in ("will-change", "infinite-loop", "filter-animated", "duration-literal"):
            self.assertIn(rule, self.rules)

    def test_layout_finding_names_the_property(self):
        details = [f["detail"] for f in self.payload["results"] if f["rule"] == "layout-property"]
        self.assertTrue(any("height" in d for d in details), details)

    def test_reduced_motion_reported_missing(self):
        self.assertFalse(self.payload["summary"]["reduced_motion_handled"])

    def test_every_finding_has_a_line(self):
        for finding in self.payload["results"]:
            self.assertGreaterEqual(finding["line"], 0)
            self.assertIn(finding["severity"], ("high", "medium", "info"))


class CleanFile(unittest.TestCase):
    def test_plain_markup_has_nothing_to_report(self):
        code, out = run([str(ROOT / "tests" / "fixtures" / "plain.html"), "--strict", "--json"])
        self.assertEqual(json.loads(out)["summary"]["findings"], 0)
        self.assertEqual(code, 0)


class InlineStyleAndTimers(unittest.TestCase):
    """An inline style object and a timer delay are the same literal as CSS."""

    def scan(self, name, text):
        directory = tempfile.mkdtemp()
        path = pathlib.Path(directory) / name
        path.write_text(text, encoding="utf-8")
        findings = []
        motion_audit.audit_file(path, text, findings)
        return findings

    def test_layout_property_in_an_inline_style_object(self):
        text = (
            "export function Bad({ open }) {\n"
            "  return <div style={{ width: open ? 320 : 0, transition: 'width 300ms linear' }}>x</div>;\n"
            "}\n"
        )
        rules = [finding["rule"] for finding in self.scan("Bad.jsx", text)]
        self.assertIn("layout-property", rules)

    def test_transform_in_an_inline_style_object_is_not_layout(self):
        text = (
            "export function Good() {\n"
            "  return <div style={{ transition: 'transform 160ms ease' }}>x</div>;\n"
            "}\n"
        )
        rules = [finding["rule"] for finding in self.scan("Good.jsx", text)]
        self.assertNotIn("layout-property", rules)

    def test_a_stagger_handed_to_settimeout_is_a_duration_literal(self):
        text = (
            "const timers = tasks.map((_, index) => setTimeout(() => setShown(index + 1), index * 55));\n"
        )
        rules = [finding["rule"] for finding in self.scan("List.jsx", text)]
        self.assertIn("duration-literal", rules)

    def test_a_named_motion_constant_is_not_a_literal(self):
        text = "setTimeout(close, STAGGER_MS);\n"
        rules = [finding["rule"] for finding in self.scan("List.jsx", text)]
        self.assertNotIn("duration-literal", rules)

    def test_a_zero_delay_is_not_a_duration(self):
        text = "setTimeout(close, 0);\n"
        rules = [finding["rule"] for finding in self.scan("List.jsx", text)]
        self.assertNotIn("duration-literal", rules)


class NoDependencies(unittest.TestCase):
    def test_imports_are_standard_library(self):
        source = (ROOT / "scripts" / "motion_audit.py").read_text(encoding="utf-8")
        imports = {
            line.split()[1].split(".")[0]
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        }
        stdlib = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else set()
        if stdlib:
            self.assertTrue(imports <= stdlib, imports - stdlib)


if __name__ == "__main__":
    unittest.main()
