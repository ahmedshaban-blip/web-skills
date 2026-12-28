"""The project's colours, type, radii and viewport, validated.

The preview draws with the project's own tokens, so a missing colour is a
question for the user, not something the page fills in.
"""
from .blocks import parse as parse_blocks
from .errors import SpecError
from .fields import Problems, is_hex, is_number, num, text

COLORS = ("surface", "surfaceAlt", "text", "muted", "accent", "onAccent", "border")
TYPE_ROLES = ("display", "title", "body", "label")
RADII = ("card", "button")
THEMES = ("dark", "light")
DIRECTIONS = ("ltr", "rtl")


def parse(raw):
    """Validate the page: tokens, viewport, direction and blocks."""
    problems = Problems()
    if not isinstance(raw, dict):
        raise SpecError(["the spec must be a JSON object"])
    page = raw.get("page")
    if not isinstance(page, dict):
        raise SpecError(["page: missing - it holds the project's tokens and the blocks"])
    tokens = page.get("tokens")
    if not isinstance(tokens, dict):
        raise SpecError([
            "page.tokens: missing - the preview draws with the project's own tokens, so read "
            "them from the project first (references/preview.md)",
        ])

    colors = {}
    raw_colors = tokens.get("colors")
    if not isinstance(raw_colors, dict):
        problems.add("page.tokens.colors", "missing - it needs %s" % ", ".join(COLORS))
    else:
        for key in COLORS:
            value = raw_colors.get(key)
            if value is None:
                problems.add("page.tokens.colors.%s" % key, "missing - every colour must come "
                                                             "from the project")
            elif not is_hex(value):
                problems.add("page.tokens.colors.%s" % key,
                             "must be a hex colour like #1A1A1A, got %r" % (value,))
            else:
                colors[key] = value
        for key in raw_colors:
            if key not in COLORS:
                problems.suggest("page.tokens.colors", key, COLORS)

    family, roles = None, {}
    raw_type = tokens.get("type")
    if not isinstance(raw_type, dict):
        problems.add("page.tokens.type", "missing - it needs family and the four roles")
    else:
        family = text(problems, "page.tokens.type", raw_type, "family")
        for role in TYPE_ROLES:
            path = "page.tokens.type.%s" % role
            raw_role = raw_type.get(role)
            if not isinstance(raw_role, dict):
                problems.add(path, "missing - needs size, and optionally weight, height, tracking")
                continue
            values = {
                "size": num(problems, path, raw_role, "size", lo=6, hi=240),
                "weight": num(problems, path, raw_role, "weight", lo=100, hi=900,
                              required=False, default=400),
                "height": num(problems, path, raw_role, "height", lo=0.5, hi=4,
                              required=False, default=1.35),
                "tracking": num(problems, path, raw_role, "tracking", lo=-5, hi=10,
                                required=False, default=0),
            }
            if values["size"] is not None:
                roles[role] = values

    radii = {}
    raw_radii = tokens.get("radii")
    if not isinstance(raw_radii, dict):
        problems.add("page.tokens.radii", "missing - it needs card and button")
    else:
        for key in RADII:
            value = num(problems, "page.tokens.radii", raw_radii, key, lo=0, hi=400)
            if value is not None:
                radii[key] = value

    unit = tokens.get("space", 8)
    if not is_number(unit) or not 1 <= unit <= 32:
        problems.add("page.tokens.space", "must be a number between 1 and 32")
        unit = 8

    raw_viewport = page.get("viewport") or {}
    if not isinstance(raw_viewport, dict):
        problems.add("page.viewport", "must be an object with width and height")
        raw_viewport = {}
    viewport = {
        "width": num(problems, "page.viewport", raw_viewport, "width", lo=320, hi=2400,
                     required=False, default=1120),
        "height": num(problems, "page.viewport", raw_viewport, "height", lo=320, hi=1600,
                      required=False, default=720),
    }

    theme = page.get("theme") or "dark"
    if theme not in THEMES:
        problems.add("page.theme", "must be one of %s, got %r" % (", ".join(THEMES), theme))
        theme = "dark"
    direction = page.get("direction") or "ltr"
    if direction not in DIRECTIONS:
        problems.add("page.direction", "must be ltr or rtl, got %r" % (direction,))
        direction = "ltr"

    blocks, block_ids = parse_blocks(problems, page.get("blocks"))
    return problems, {
        "name": page.get("name") or "Page",
        "job": page.get("job"),
        "mode": page.get("mode") or "medium",
        "theme": theme,
        "direction": direction,
        "tokens": {"colors": colors, "family": family, "type": roles,
                   "radii": radii, "space": unit},
        "viewport": viewport,
        "blocks": blocks,
        "block_ids": block_ids,
    }
