"""The skill's own numbers, read from SKILL.md and references/motion.md.

The preview never keeps its own copy of a duration, a distance or a curve. Every
number it prints is parsed from the two files the skill ships, so a card set to
Bold shows the values that will actually be built, and editing the skill's table
edits the preview with it.
"""
import re

from . import paths

MODES = ("calm", "medium", "bold")


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def tables(text):
    """Every markdown table in a document, each a list of rows of cells."""
    found, block = [], []
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            block.append(_cells(line))
        elif block:
            found.append(block)
            block = []
    if block:
        found.append(block)
    return found


def _is_divider(row):
    return all(set(cell) <= set("-: ") and cell for cell in row)


def _mode_columns(header):
    """The index of each mode's column, from a header that names the modes."""
    index = {}
    for position, cell in enumerate(header):
        low = cell.lower()
        for mode in MODES:
            if mode in low and mode not in index:
                index[mode] = position
    return index if len(index) == 3 else {}


def mode_defaults():
    """The three-mode table in SKILL.md: enter/exit, travel, stagger, caps."""
    text = _read(paths.SKILL_MD)
    for rows in tables(text):
        columns = _mode_columns(rows[0])
        if not columns:
            continue
        by_name = {}
        for row in rows[1:]:
            if _is_divider(row) or not row or not row[0]:
                continue
            by_name[row[0].strip("* ").lower()] = row
        if "enter / exit" not in by_name:
            continue
        out = {}
        for mode in MODES:
            column = columns[mode]
            out[mode] = _mode_row(by_name, column)
        return out
    raise RuntimeError("SKILL.md has no three-mode table with an 'Enter / exit' row")


def _cell(by_name, name, column):
    row = by_name.get(name)
    if not row or column >= len(row):
        return ""
    return row[column]


def _mode_row(by_name, column):
    enter = _cell(by_name, "enter / exit", column)
    travel = _cell(by_name, "travel", column)
    stagger = _cell(by_name, "stagger", column)
    overshoot = _cell(by_name, "overshoot", column)
    shared = _cell(by_name, "shared element (view transition)", column)
    total = _cell(by_name, "total enter sequence", column)
    easing = _cell(by_name, "easing", column)

    pair = re.search(r"(\d+)\s*/\s*(\d+)\s*ms", enter)
    distance = re.search(r"(\d+(?:\.\d+)?)\s*px", travel)
    scale = re.search(r"scale\s*([\d.]+)", travel)
    stagger_ms = re.search(r"(\d+)\s*ms", stagger)
    stagger_max = re.search(r"max\s*(\d+)", stagger)
    overshoot_value = re.search(r"([\d.]+)", overshoot)
    shared_ms = re.search(r"(\d+)\s*ms", shared)
    cap = re.search(r"(\d+)\s*ms", total)
    first_ease = easing.split("/")[0].split(",")[0].strip()

    return {
        "enter": int(pair.group(1)) if pair else None,
        "exit": int(pair.group(2)) if pair else None,
        "distance": float(distance.group(1)) if distance else None,
        "scale": float(scale.group(1)) if scale else None,
        "stagger": int(stagger_ms.group(1)) if stagger_ms else 0,
        "staggerMax": int(stagger_max.group(1)) if stagger_max else (1 if not stagger_ms else 5),
        "overshoot": float(overshoot_value.group(1)) if overshoot_value else None,
        "shared": int(shared_ms.group(1)) if shared_ms else 0,
        "cap": int(cap.group(1)) if cap else None,
        "easing": first_ease,
        "source": "SKILL.md, the three modes table",
    }


def slug(name):
    """"Route / page change" -> "route-page-change"."""
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")


def decision_rows():
    """The per-interaction decision table in references/motion.md §1."""
    text = _read(paths.MOTION_MD)
    for rows in tables(text):
        columns = _mode_columns(rows[0])
        if not columns or len(rows[0]) != 5:
            continue
        if "interaction" not in rows[0][0].lower():
            continue
        out = []
        for position, row in enumerate(rows[1:]):
            if _is_divider(row) or len(row) < 5 or not row[0]:
                continue
            interaction = row[0].strip("* ").strip()
            out.append({
                "id": slug(interaction),
                "interaction": interaction,
                "pattern": row[1],
                "order": position,
                "cells": {mode: row[columns[mode]] for mode in MODES},
            })
        return out
    raise RuntimeError("references/motion.md has no decision table with calm/medium/bold columns")


def curves():
    """The easing vocabulary in references/motion.md §4: token -> CSS value."""
    text = _read(paths.MOTION_MD)
    found = {}
    for rows in tables(text):
        for row in rows:
            if len(row) < 2:
                continue
            token = row[0].strip("` ")
            css = row[1].strip("` ")
            if token.startswith("--ease") or token == "linear":
                found[token] = css
    if not found:
        raise RuntimeError("references/motion.md has no easing table")
    return found


def curve_for(name, table):
    """The CSS for an easing name as the skill writes it ("ease-out quint")."""
    key = "--" + re.sub(r"[\s_]+", "-", name.strip().lower())
    for candidate in (key, key + "-cubic", key + "-quint"):
        if candidate in table:
            return table[candidate]
    return table.get("--ease-out-cubic")


def sources():
    return {"mode_defaults": "SKILL.md", "rows": "references/motion.md §1",
            "curves": "references/motion.md §4"}
