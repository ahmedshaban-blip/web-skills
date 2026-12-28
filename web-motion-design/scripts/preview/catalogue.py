"""The decision table as a lookup: a row id plus a mode in, the numbers out.

The rows come from references/motion.md and the mode caps from SKILL.md, through
skill_tables. Nothing here holds a duration of its own; this module only decides
which shape a row draws and turns the parsed numbers into a from/to state.
"""
import difflib

from . import cell, skill_tables

# Which shape a row is drawn with. The numbers still come from the skill; this
# table only says whether the motion is a transition on opacity and transform, a
# keyframe sequence, or a state change with nothing to time.
SHAPES = {
    "route-page-change": ("fade-rise", "opacity, transform"),
    "tab-segmented-content": ("fade-slide", "opacity, transform"),
    "list-item-enter": ("fade-rise", "opacity, transform"),
    "list-item-remove": ("fade-slide", "opacity, transform"),
    "modal-dialog": ("fade-scale-rise", "opacity, transform"),
    "drawer-sheet": ("slide", "transform"),
    "popover-menu-tooltip": ("fade-scale", "opacity, transform"),
    "expand-collapse": ("fade-rise", "opacity, transform"),
    "accordion-disclosure": ("fade-rise", "opacity, transform"),
    "hover-press": ("press", "transform"),
    "toggle-chip-tab-selected-row": ("thumb", "transform"),
    "loading-indeterminate": ("anim:sweep", "transform"),
    "skeleton-content": ("crossfade", "opacity"),
    "success": ("anim:pop", "transform"),
    "error": ("anim:shake", "transform"),
    "number-or-value-change": ("crossfade", "opacity"),
    "shared-element": ("fade-scale", "opacity, transform"),
    "3d-flip-turn": ("flip", "transform"),
    "scroll-reveal": ("fade-rise", "opacity, transform"),
    "scroll-linked-header": ("fade", "opacity"),
    "drag-release-snap": ("snap", "transform"),
}

SHAPE_NOTES = {
    "expand-collapse": ("The demo fades the content in; the code block prints the "
                        "grid-template-rows version the skill asks for."),
    "accordion-disclosure": ("The demo fades the content in; the code block prints the "
                             "grid-template-rows version the skill asks for."),
}

_cache = {}


def _load():
    if not _cache:
        _cache["defaults"] = skill_tables.mode_defaults()
        _cache["rows"] = {row["id"]: row for row in skill_tables.decision_rows()}
        _cache["order"] = [row["id"] for row in skill_tables.decision_rows()]
        _cache["curves"] = skill_tables.curves()
    return _cache


def defaults(mode):
    return dict(_load()["defaults"][mode])


def row_ids():
    return list(_load()["order"])


def find(name):
    """A row by id or by the interaction's own name."""
    data = _load()
    if name in data["rows"]:
        return data["rows"][name]
    wanted = skill_tables.slug(name)
    if wanted in data["rows"]:
        return data["rows"][wanted]
    return None


def suggest(name):
    near = difflib.get_close_matches(skill_tables.slug(name), row_ids(), n=3, cutoff=0.4)
    return near


def _state(shape, numbers):
    distance = numbers["distance"] if numbers["distance"] is not None else 16.0
    scale = numbers["scale"] if numbers["scale"] is not None else 0.96
    if shape == "fade-rise":
        return {"opacity": 0.0, "y": distance}, {"opacity": 1.0, "y": 0.0}
    if shape == "fade-slide":
        return {"opacity": 0.0, "x": distance}, {"opacity": 1.0, "x": 0.0}
    if shape == "slide":
        return {"x": distance, "opacity": 0.7}, {"x": 0.0, "opacity": 1.0}
    if shape == "scale-in":
        return {"opacity": 0.0, "scale": scale}, {"opacity": 1.0, "scale": 1.0}
    if shape == "fade-scale":
        return {"opacity": 0.0, "scale": scale}, {"opacity": 1.0, "scale": 1.0}
    if shape == "fade-scale-rise":
        return ({"opacity": 0.0, "scale": scale, "y": distance},
                {"opacity": 1.0, "scale": 1.0, "y": 0.0})
    if shape == "press":
        return {"scale": scale}, {"scale": 1.0}
    if shape == "thumb":
        return {"x": distance}, {"x": 0.0}
    if shape == "snap":
        return {"x": max(distance, 24.0)}, {"x": 0.0}
    if shape == "flip":
        return {"rotateY": numbers["angle"] if numbers["angle"] is not None else 6.0}, \
               {"rotateY": 0.0}
    return {"opacity": 0.0}, {"opacity": 1.0}


def resolve(row_id, mode, targets=1):
    """One row in one mode: the skill's numbers, the shape, and the from/to state."""
    data = _load()
    row = data["rows"][row_id]
    numbers = cell.parse(row["cells"][mode], mode, data["defaults"][mode], data["curves"])
    shape, props = SHAPES.get(row_id, ("fade-rise", "opacity, transform"))
    if shape == "anim:sweep" and "pulse" in numbers["phrase"].lower():
        shape = "anim:pulse"
    if row_id == "route-page-change" and numbers["scale"] is not None and numbers["scale"] < 1:
        shape = "fade-scale-rise"
    start, end = _state(shape, numbers)
    total = cell.total_enter(numbers, targets)
    cap = data["defaults"][mode]["cap"]
    return {
        "row": row_id,
        "interaction": row["interaction"],
        "pattern": row["pattern"],
        "order": row["order"],
        "mode": mode,
        "phrase": numbers["phrase"],
        "drawable": numbers["drawable"],
        "reason": numbers.get("reason"),
        "duration": numbers["duration"],
        "exit": numbers["exit"],
        "distance": numbers["distance"],
        "angle": numbers["angle"],
        "scale": numbers["scale"],
        "stagger": numbers["stagger"],
        "staggerMax": numbers["staggerMax"],
        "overshoot": numbers["overshoot"],
        "easing": numbers["easing"],
        "easing_css": numbers["easing_css"],
        "easing_note": numbers.get("easing_note"),
        "source": numbers["source"],
        "shape": shape,
        "props": props,
        "from": start,
        "to": end,
        "total": total,
        "cap": cap,
        "over_cap": bool(cap and total > cap),
        "shape_note": SHAPE_NOTES.get(row_id),
        "hold": 900,
    }
