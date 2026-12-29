"""One proposal: what it names, what it moves, and its numbers in all three modes."""
from . import catalogue
from .fields import num, parse_state, text
from .spec_motion import override as parse_override, payload as mode_payload

PROPOSAL_KEYS = ("id", "name", "group", "row", "mode", "why", "targets", "motion",
                 "exit", "reduced", "hold")
MODES = catalogue.skill_tables.MODES


def _targets(problems, path, raw, block_ids):
    targets = []
    if not isinstance(raw, list) or not raw:
        problems.add("%s.targets" % path, "name the blocks this motion moves, e.g. [\"hero\"]")
        return targets
    for target in raw:
        if not isinstance(target, str):
            problems.add("%s.targets" % path, "every target must be a block id string")
        elif target not in block_ids:
            problems.add("%s.targets" % path, "%r is not a block id in page.blocks" % target,
                         "known ids: %s" % (", ".join(sorted(block_ids))))
        elif target not in targets:
            targets.append(target)
    return targets


def _row(problems, path, raw):
    if raw is None:
        problems.add(path, "needs a row from references/motion.md, so every number on the card "
                           "comes from the skill; run `motion_preview.py rows` for the ids")
        return None
    found = catalogue.find(raw) if isinstance(raw, str) else None
    if found is None:
        near = catalogue.suggest(str(raw))
        problems.add("%s.row" % path, "%r is not a row in references/motion.md" % (raw,),
                     "did you mean %s?" % ", ".join(near) if near
                     else "rows: %s" % ", ".join(catalogue.row_ids()))
        return None
    return found["id"]


def parse(problems, index, prop, page, page_mode, group_ids, seen_ids):
    """Validate one proposal and resolve it; returns None when it cannot be used."""
    path = "proposals[%d]" % index
    if not isinstance(prop, dict):
        problems.add(path, "must be an object")
        return None
    for key in prop:
        if key not in PROPOSAL_KEYS:
            problems.suggest(path, key, PROPOSAL_KEYS)
    pid = text(problems, path, prop, "id")
    if pid is not None:
        if not all(ch.isalnum() or ch in "-_" for ch in pid):
            problems.add("%s.id" % path, "use letters, digits, - and _ only, got %r" % pid)
            pid = None
        elif pid in seen_ids:
            problems.add("%s.id" % path, "duplicate proposal id %r" % pid)
            pid = None
        else:
            seen_ids.add(pid)
    name = text(problems, path, prop, "name")
    mode = prop.get("mode") or page_mode
    if mode not in MODES:
        problems.add("%s.mode" % path, "must be one of %s" % ", ".join(MODES))
        mode = page_mode
    group = prop.get("group")
    if group is not None and group_ids and group not in group_ids:
        problems.add("%s.group" % path, "%r is not a declared group" % group,
                     "declared: %s" % ", ".join(group_ids))
        group = None
    targets = _targets(problems, "%s.targets" % path, prop.get("targets"), page["block_ids"])
    row = _row(problems, path, prop.get("row"))
    stated = parse_override(problems, "%s.motion" % path, prop.get("motion"))

    reduced = prop.get("reduced")
    if reduced is not None and not isinstance(reduced, dict):
        problems.add("%s.reduced" % path, "must be an object like {\"duration\": 1}")
        reduced = None
    reduced_ms = num(problems, "%s.reduced" % path, reduced or {}, "duration",
                     lo=0, hi=2000, required=False, default=1)

    exit_raw = prop.get("exit")
    exit_spec = None
    if exit_raw is not None:
        if not isinstance(exit_raw, dict):
            problems.add("%s.exit" % path, "must be an object with duration and easing")
        else:
            from .spec_motion import easing as parse_easing
            duration = num(problems, "%s.exit" % path, exit_raw, "duration",
                           lo=0, hi=60000, required=False)
            exit_spec = {
                "duration": int(duration) if duration is not None else None,
                "easing": parse_easing(problems, "%s.exit.easing" % path, exit_raw.get("easing")),
                "from": parse_state(problems, "%s.exit.from" % path, exit_raw.get("from")),
                "to": parse_state(problems, "%s.exit.to" % path, exit_raw.get("to")),
            }
    hold = num(problems, path, prop, "hold", lo=0, hi=20000, required=False, default=900)

    modes = {}
    if row:
        for each in MODES:
            resolved = catalogue.resolve(row, each, max(1, len(targets)))
            resolved = mode_payload(resolved, stated, max(1, len(targets)))
            resolved["hold"] = int(hold)
            resolved["exit"] = exit_spec or {
                "duration": resolved["exit"], "easing": None, "from": {}, "to": {}}
            modes[each] = resolved
    return {
        "id": pid, "name": name, "group": group, "row": row, "mode": mode,
        "why": prop.get("why"), "targets": targets, "modes": modes,
        "override": bool(stated), "reduced": {"duration": reduced_ms},
    }
