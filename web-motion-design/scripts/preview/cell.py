"""One cell of the decision table, read as numbers.

references/motion.md writes each mode's motion as a sentence: "600 ms fade +
16px rise; exit 400 ms ease-in". This turns that sentence into the values the
page needs, and never invents one: when a cell states no duration, the card
shows the skill's wording instead of a made-up number.
"""
import re

from . import skill_tables

# Longest first: "ease-out cubic" must win over "ease-out".
EASINGS = (
    "ease-in-out cubic", "ease-out cubic", "ease-in cubic",
    "ease-out quint", "ease-in quint", "ease-out back", "ease-in back",
    "ease-in-out", "ease-out", "ease-in", "spring", "linear",
)

ENTER_RE = re.compile(r"(\d+)\s*ms")
EXIT_RES = (re.compile(r"exit\s*(\d+)\s*ms", re.I), re.compile(r"(\d+)\s*ms\s*out", re.I))
DISTANCE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*px")
SCALE_RE = re.compile(r"scale\s*([\d.]+)")
OVERSHOOT_RES = (re.compile(r"([\d.]+)\s*overshoot", re.I), re.compile(r"overshoot\s*([\d.]+)", re.I))
STAGGER_RES = (
    re.compile(r"(\d+)\s*ms\s*stagger", re.I),
    re.compile(r"stagger(?:ed)?\s*(?:of\s*)?(\d+)\s*ms", re.I),
)
STAGGER_MAX_RE = re.compile(r"max\s*(\d+)", re.I)
POP_RE = re.compile(r"pop[^;]*?→\s*([\d.]+)")
ANGLE_RE = re.compile(r"([\d.]+)\s*(?:°|degrees?)", re.I)


def _first(patterns, text):
    for pattern in patterns:
        found = pattern.search(text)
        if found:
            return found.group(1)
    return None


def easing_name(cell, default):
    low = cell.lower()
    for name in EASINGS:
        if name in low:
            return name
    return default


def parse(cell, mode, defaults, curve_table):
    """The numbers one decision-table cell states, plus the skill's own wording."""
    phrase = " ".join(cell.split())
    enter = ENTER_RE.search(phrase)
    duration = int(enter.group(1)) if enter else None
    exit_raw = _first(EXIT_RES, phrase)
    distance = DISTANCE_RE.search(phrase)
    scale = SCALE_RE.search(phrase)
    overshoot = _first(OVERSHOOT_RES, phrase)
    if overshoot is None and "pop" in phrase.lower():
        pop = POP_RE.search(phrase)
        overshoot = pop.group(1) if pop else None
    stagger = _first(STAGGER_RES, phrase)
    stagger_max = STAGGER_MAX_RE.search(phrase)
    angle = ANGLE_RE.search(phrase)
    name = easing_name(phrase, defaults["easing"])
    out = {
        "phrase": phrase,
        "drawable": duration is not None,
        "duration": duration,
        "exit": int(exit_raw) if exit_raw else None,
        "distance": float(distance.group(1)) if distance else None,
        "scale": float(scale.group(1)) if scale else None,
        "overshoot": float(overshoot) if overshoot else None,
        "angle": float(angle.group(1)) if angle else None,
        "stagger": int(stagger) if stagger else 0,
        "staggerMax": int(stagger_max.group(1)) if stagger_max else defaults["staggerMax"],
        "easing": name,
        "easing_css": skill_tables.curve_for(name, curve_table),
        "source": "references/motion.md §1, %s column" % mode,
    }
    if out["drawable"] is False:
        out["reason"] = ("the skill states no duration for this row in %s mode, so the card "
                         "shows its wording instead of a number the build would not use" % mode)
    if name == "spring":
        out["easing_note"] = ("a spring has no cubic-bezier; the page uses the skill's "
                              "ease-out quint curve for it and the code block says so")
    return out


def total_enter(motion, targets):
    """Enter plus the stagger spread the card will actually run."""
    if not motion["duration"]:
        return 0
    spread = min(max(0, targets - 1), max(1, motion["staggerMax"]) - 1) * motion["stagger"]
    return motion["duration"] + spread
