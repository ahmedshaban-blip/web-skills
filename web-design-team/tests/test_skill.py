"""Structural checks for the web-design-team skill: the frontmatter, the lesson
pointer, the routing to every reference and to the four skills it hands work to,
the house rules, and the parts of the team pipeline the skill exists for."""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_DIR.parent
SKILL = SKILL_DIR / "SKILL.md"
REF_DIR = SKILL_DIR / "references"
REFERENCES = sorted(REF_DIR.glob("*.md"))
MARKDOWN = [SKILL] + REFERENCES
MAX_LINES = 150
POINTER = ("Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. "
           "Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).")
BANNED = [
    "delve", "leverage", "seamless", "robust", "comprehensive", "holistic",
    "streamline", "empower", "utilize", "groundbreaking", "underscore",
]
DASHES = ["\u2014", "\u2013"]
FLUTTER = ["flutter", "dart", "widget", "mediaquery", "screenutil", "core/theming", "adb", "pubspec"]
LINK = re.compile(r"\]\(([^)\s]+)\)")
ROUTED = ["web-motion-design", "web-hillclimb", "web-performance-optimization", "design-auditor"]


def read(path):
    return path.read_text(encoding="utf-8")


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

    def test_the_description_names_the_four_skills_it_hands_work_to(self):
        description = frontmatter(read(SKILL))["description"]
        for name in ROUTED:
            self.assertIn(name, description, name)


class SizeTest(unittest.TestCase):
    def test_every_hand_written_page_is_under_the_cap(self):
        for page in MARKDOWN:
            count = len(read(page).splitlines())
            self.assertLessEqual(count, MAX_LINES, "%s is %d lines" % (page.name, count))


class LessonPointerTest(unittest.TestCase):
    def test_pointer_is_line_seven_and_appears_once(self):
        lines = read(SKILL).splitlines()
        self.assertEqual(lines[6], POINTER)
        self.assertEqual(read(SKILL).count("](lessons.md)"), 1)

    def test_lessons_file_exists(self):
        self.assertTrue((SKILL_DIR / "lessons.md").exists())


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

    def test_the_four_routed_skills_exist_in_the_repo(self):
        for name in ROUTED:
            self.assertTrue((REPO_ROOT / name / "SKILL.md").exists(), name)

    def test_the_skill_routes_instead_of_restating(self):
        skill = read(SKILL)
        self.assertIn("web-motion-design", skill)
        self.assertIn("web-hillclimb", skill)
        self.assertIn("web-performance-optimization", skill)
        self.assertIn("design-auditor", skill)
        self.assertIn("routes to them instead of restating them", skill)


class HouseRulesTest(unittest.TestCase):
    def test_no_em_or_en_dashes(self):
        for page in MARKDOWN:
            for dash in DASHES:
                self.assertNotIn(dash, read(page), page.name)

    def test_no_inflated_vocabulary(self):
        for page in MARKDOWN:
            body = read(page).lower()
            for word in BANNED:
                self.assertNotIn(word, body, "%s uses %r" % (page.name, word))

    def test_no_flutter_leftovers(self):
        for page in MARKDOWN:
            body = read(page).lower()
            for word in FLUTTER:
                self.assertNotIn(word, body, "%s carries %r" % (page.name, word))


class TeamTest(unittest.TestCase):
    def test_the_six_roles_are_named_in_order(self):
        team = read(REF_DIR / "team.md")
        roles = ["Design Lead", "UX / IA", "UI Designer", "Motion Designer",
                 "Accessibility", "Frontend Lead"]
        positions = [team.find("## %d. %s" % (i + 1, role)) for i, role in enumerate(roles)]
        self.assertNotIn(-1, positions, positions)
        self.assertEqual(positions, sorted(positions))

    def test_the_edit_path_runs_roles_on_the_delta(self):
        team = read(REF_DIR / "team.md")
        self.assertIn("## On an edit to an existing page", team)
        for role in ("Design Lead", "UX / IA", "UI Designer", "Motion Designer",
                     "Accessibility", "Frontend Lead"):
            self.assertIn("| %s |" % role, team, role)
        self.assertIn("when the change touches the visual system", team)
        self.assertIn("when the change involves motion", team)


class StandardsTest(unittest.TestCase):
    def test_fourteen_standards_numbered_without_gaps(self):
        standards = read(REF_DIR / "standards.md")
        numbers = [int(n) for n in re.findall(r"^## (\d+)\. ", standards, re.M)]
        self.assertEqual(numbers, list(range(1, 15)))

    def test_each_standard_states_a_pass_condition(self):
        standards = read(REF_DIR / "standards.md")
        self.assertEqual(standards.count("**Pass:**"), 14)

    def test_the_web_specific_conditions_are_stated(self):
        standards = read(REF_DIR / "standards.md")
        self.assertIn("44 by 44 CSS pixels", standards)
        self.assertIn("200% zoom", standards)
        self.assertIn("skeleton", standards)
        self.assertIn("Right-to-left", standards)


class GatesTest(unittest.TestCase):
    def test_all_five_gates_are_defined(self):
        gates = read(REF_DIR / "gates.md")
        for n in range(5):
            self.assertIn("## Gate %d" % n, gates)

    def test_the_styling_route_gate_asks_the_web_question(self):
        gates = read(REF_DIR / "gates.md")
        for needle in ("Tailwind", "CSS custom properties", "CSS-in-JS",
                       "container queries", "clamp()", "tailwind.config"):
            self.assertIn(needle, gates, needle)

    def test_the_token_gate_and_the_edit_gate(self):
        gates = read(REF_DIR / "gates.md")
        self.assertIn("src/core/theme", gates)
        self.assertIn("The roles run on the delta", gates)
        self.assertIn("all five members", gates)


class AntiSlopTest(unittest.TestCase):
    def test_the_banned_list_is_stated(self):
        page = read(REF_DIR / "anti-slop.md").lower()
        for needle in ("terracotta", "neon green", "purple", "inter as the default font",
                       "geist", "shadcn", "glassmorphism", "lorem", "gradient", "emoji",
                       "eyebrow", "monospace"):
            self.assertIn(needle, page, needle)

    def test_the_positive_condition_is_stated(self):
        page = read(REF_DIR / "anti-slop.md")
        for needle in ("one written concept", "signature element", "real content",
                       "decisions justified by reason"):
            self.assertIn(needle.lower(), page.lower(), needle)

    def test_findings_carry_one_of_the_two_labels(self):
        page = read(REF_DIR / "anti-slop.md")
        self.assertIn("confirmed from the code", page)
        self.assertIn("likely from reading", page)

    def test_the_three_checks_are_named(self):
        page = read(REF_DIR / "anti-slop.md")
        for needle in ("Automated scan of the code", "Visual check on a screenshot",
                       "Review against the brief"):
            self.assertIn(needle, page)

    def test_the_skill_stands_alone(self):
        page = read(REF_DIR / "anti-slop.md")
        self.assertIn("not a dependency", page)
        self.assertIn("stands alone", page)


class CouncilTest(unittest.TestCase):
    def test_five_members_each_pass_or_fail_with_one_reason(self):
        council = read(REF_DIR / "council.md")
        members = ["Design Critic", "UX Critic", "Accessibility Auditor",
                   "Frontend Auditor", "Design Lead"]
        positions = [council.find("## %d. %s" % (i + 1, name)) for i, name in enumerate(members)]
        self.assertNotIn(-1, positions, positions)
        self.assertEqual(positions, sorted(positions))
        self.assertIn("No delivery before all five pass", council)
        self.assertIn("one reason only", council)

    def test_all_five_review_an_edit(self):
        council = read(REF_DIR / "council.md")
        self.assertIn("All five members review every edit", council)
        self.assertIn("did the edit break the concept", council)

    def test_skeleton_sync_blocks_two_members(self):
        council = read(REF_DIR / "council.md")
        self.assertIn("blocking item for two members", council)
        self.assertIn("UX Critic and the Frontend Auditor", council)

    def test_two_rounds_then_escalation(self):
        council = read(REF_DIR / "council.md")
        self.assertIn("Two rounds per failing item", council)
        self.assertIn("escalates to the user", council)
        self.assertIn("the Design Lead decides", council)
        self.assertIn("No delivery with an open fail", council)
        self.assertIn("verdicts are written into", council)


class BuildRulesTest(unittest.TestCase):
    def test_one_component_per_file_and_the_line_cap(self):
        build = read(REF_DIR / "build.md")
        self.assertIn("One component per file", build)
        self.assertIn("150 lines per file", build)
        self.assertIn("tokens, never literals", build.lower())

    def test_the_font_rule(self):
        build = read(REF_DIR / "build.md")
        self.assertIn("Cairo", build)
        standards = read(REF_DIR / "standards.md")
        self.assertIn("Cairo as the default", standards)
        gates = read(REF_DIR / "gates.md")
        self.assertIn("Cairo is the default", gates)

    def test_states_are_components(self):
        build = read(REF_DIR / "build.md")
        self.assertIn("A component test per state", build)


class PerformanceTest(unittest.TestCase):
    def test_it_hands_the_audit_over_instead_of_repeating_it(self):
        page = read(REF_DIR / "performance.md")
        self.assertIn("web-performance-optimization", page)
        self.assertIn("Do not restate its catalogue", page)

    def test_it_names_the_leaks_and_the_labels(self):
        page = read(REF_DIR / "performance.md")
        self.assertIn("requestAnimationFrame", page)
        self.assertIn("suspected from reading", page)


class HillclimbTest(unittest.TestCase):
    def test_the_optional_stage_is_defined(self):
        page = read(REF_DIR / "hillclimb.md")
        self.assertIn("web-hillclimb", page)
        self.assertIn("Playwright", page)
        self.assertIn("Default 3", page)
        self.assertIn("proposal, never an execution", page)
        self.assertIn("council's weakest item", page)

    def test_the_skill_offers_it_after_the_council(self):
        skill = read(SKILL)
        self.assertIn("## After the council: the optional hillclimb", skill)
        self.assertIn("hillclimb.md", skill)


class CopyRuleTest(unittest.TestCase):
    def test_the_copy_section_is_conditional(self):
        skill = read(SKILL)
        self.assertIn("## Copy, when there is copy", skill)
        self.assertIn("skips this section", skill)

class AuditLayerTest(unittest.TestCase):
    """The audit layer: step 0, the ten stages, the evidence rule, the matrices,
    the token audit, the report, and the fixtures that calibrate it."""

    def test_step_zero_is_stated_and_runs_first(self):
        skill = read(SKILL)
        self.assertIn("| 0 | Understanding |", skill)
        self.assertIn("Understanding first, then the audit", skill)
        page = read(REF_DIR / "understanding.md")
        for field in ("Product type", "Domain", "Users", "Job", "Identity", "Reference", "Concept"):
            self.assertIn("**%s:**" % field, page, field)
        self.assertIn("exits 2", page)

    def test_the_ten_stages_are_defined(self):
        page = read(REF_DIR / "audit.md")
        for n in range(1, 11):
            self.assertIn("## %d. " % n, page)
        self.assertIn("node scripts/audit.mjs", page)
        self.assertIn("web-design-audit/1", page)

    def test_the_evidence_rule_and_the_labels(self):
        page = read(REF_DIR / "evidence.md")
        self.assertIn("No evidence, no grade", page)
        self.assertIn("measured", page)
        self.assertIn("judged", page)
        self.assertIn("estimated", page)
        self.assertIn("findingsWithoutEvidence", page)

    def test_the_render_and_state_matrices(self):
        page = read(REF_DIR / "matrix.md")
        for needle in ("360, 768, 1440", "light, dark", "en, ar", "loading", "empty", "error",
                       "long text", "offline", "RTL", "LCP", "CLS", "INP", "long tasks",
                       "Horizontal scroll", "Spacing histogram"):
            self.assertIn(needle, page, needle)

    def test_the_token_audit_and_the_tailwind_adapter(self):
        page = read(REF_DIR / "tokens-audit.md")
        for needle in ("off-scale", "arbitrary", "pairs", "Duplicate values", "Orphans",
                       "Missing roles"):
            self.assertIn(needle, page, needle)

    def test_the_scripts_and_fixtures_exist(self):
        for name in ("audit.mjs", "lib/slop.mjs", "lib/tailwind.mjs", "lib/tokens.mjs",
                     "lib/geometry.mjs", "lib/render.mjs", "lib/report.mjs"):
            self.assertTrue((SKILL_DIR / "scripts" / name).exists(), name)
        for fixture in ("slop", "clean", "borderline"):
            base = SKILL_DIR / "tests" / "fixtures" / fixture
            for name in ("index.html", "styles.css", "brief.md"):
                self.assertTrue((base / name).exists(), "%s/%s" % (fixture, name))

    def test_the_schema_is_the_one_the_runner_writes(self):
        self.assertIn("web-design-audit/1", read(SKILL_DIR / "scripts" / "lib" / "report.mjs"))

    def test_a_skipped_check_is_never_a_pass(self):
        text = read(SKILL) + read(REF_DIR / "audit.md")
        self.assertIn("never as passed", text)
        self.assertIn("skipped", text)
        self.assertIn("playwright is not installed", read(REF_DIR / "audit.md"))

class CaptureTest(unittest.TestCase):
    """Capture is mandatory before the council, and it is the council's input."""

    def test_the_rule_is_stated(self):
        text = read(SKILL) + read(REF_DIR / "capture.md")
        self.assertIn("No capture, no council", text)
        self.assertIn("The council never votes blind", text)

    def test_the_one_question_has_numbered_options_and_a_default(self):
        page = read(REF_DIR / "capture.md")
        for needle in ("1. The built-in render matrix", "2. A live URL through web-hillclimb",
                       "3. Both", "the default", "ask for the URL"):
            self.assertIn(needle, page, needle)

    def test_the_two_routes_and_the_fallback(self):
        page = read(REF_DIR / "capture.md")
        self.assertIn("scripts/audit.mjs", page)
        self.assertIn("web-hillclimb", page)
        self.assertIn("only with his agreement", page)
        self.assertIn("The climb loop is **not** part of capture", page)

    def test_the_council_sits_on_the_capture(self):
        council = read(REF_DIR / "council.md")
        self.assertIn("No capture, no council", council)
        self.assertIn("capture.md", council)

    def test_the_pipeline_captures_before_it_votes(self):
        skill = read(SKILL)
        self.assertIn("| 7 | Capture |", skill)
        self.assertIn("| 8 | Council |", skill)

class RecaptureTest(unittest.TestCase):
    """A fix is re-captured before it can pass, scoped, on the same route."""

    def test_the_council_does_not_edit(self):
        council = read(REF_DIR / "council.md")
        self.assertIn("The council does not edit", council)
        self.assertIn("the role that owns the fix", council)

    def test_a_visual_fail_needs_a_crop(self):
        council = read(REF_DIR / "council.md")
        self.assertIn("A visual fail carries a screenshot crop", council)
        self.assertIn("A visual fail with no crop is not a fail", council)

    def test_the_recapture_is_scoped_and_on_the_same_route(self):
        text = read(REF_DIR / "council.md") + read(REF_DIR / "capture.md")
        self.assertIn("scoped to the cells the change touched", text)
        self.assertIn("same route", text)
        self.assertIn("not the whole matrix", text)

    def test_a_global_token_widens_it(self):
        text = read(REF_DIR / "council.md") + read(REF_DIR / "capture.md")
        self.assertIn("global token", text)
        self.assertIn("widens to every cell that uses that token", text)

    def test_no_visual_pass_without_a_post_fix_capture(self):
        text = read(REF_DIR / "council.md") + read(SKILL)
        self.assertIn("No pass on a visual item without a post-fix capture", text)

    def test_the_same_member_reviews_and_the_rounds_are_capped(self):
        council = read(REF_DIR / "council.md")
        self.assertIn("The same member who failed the item re-reviews that item", council)
        self.assertIn("Two rounds per item", council)
        self.assertIn("escalates to the user", council)


if __name__ == "__main__":
    unittest.main()
