"""Where the skill's own files are."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# scripts/preview -> scripts -> the skill
SKILL = os.path.dirname(os.path.dirname(HERE))

SKILL_MD = os.path.join(SKILL, "SKILL.md")
MOTION_MD = os.path.join(SKILL, "references", "motion.md")
TEMPLATE = os.path.join(SKILL, "assets", "preview-template.html")
STYLES = os.path.join(SKILL, "assets", "preview.css")
SCRIPT = os.path.join(SKILL, "assets", "preview.js")

EXIT_BAD_SPEC = 2
