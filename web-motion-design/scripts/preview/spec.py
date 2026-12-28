"""Validate a whole spec and resolve every proposal in all three modes.

A proposal names a row of references/motion.md; its numbers come from that row
for each of the three modes, so switching a card's mode shows what the build
would use in that mode. A proposal may override a value on purpose, and the card
says so.
"""
from . import catalogue, tokens
from .errors import SpecError
from .fields import Problems, is_number, num, parse_state, text

MODES = catalogue.skill_tables.MODES
PROPOSAL_KEYS = ("id", "name", "group", "row", "mode", "why", "targets", "motion",
                 "exit", "reduced", "hold")
MOTION_KEYS = ("duration", "easing", "from", "to", "stagger", "staggerMax")


def _easing(problems, path, raw, mode):
    if raw is None:
        return None
    if not isinstance(raw, str):
        problems.add(path, "must be an easing name like \"ease-out quint\" or a cubic-bezier")
        return None
    table = catalogue.skill_tables.curves()
    key = "--" + raw.strip().lower().replace(" ", "-").replace("_", "-")
    if key in table:
        return {"name": raw.strip(), "css": table[key]}
    if raw.startswith("cubic-bezier(") or raw == "linear":
        return {"name": raw, "css": raw}
    problems.add(path, "unknown easing %r" % raw,
                 "known: %s" % ", ".join(sorted(name.lstrip("-") for name in table)))
    return None


def _override(problems, path, raw, mode):
    """What the spec states itself, applied to every mode."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        problems.add(path, "must be an object")
        return {}
    for key in raw:
        if key not in MOTION_KEYS:
            problems.suggest(path, key, MOTION_KEYS)
    out = {}
    duration = num(problems, path, raw, "duration", lo=0, hi=60000, required=False)
    if duration is not None:
        out["duration"] = int(duration)
    easing = _easing(problems, "%s.easing" % path, raw.get("easing"), mode)
    if easing:
        out["easing"] = easing
    for key in ("from", "to"):
        if raw.get(key) is not None:
            out[key] = parse_state(problems, "%s.%s" % (path, key), raw.get(key))
    for key in ("stagger", "staggerMax"):
        value = num(problems, path, raw, key, lo=0, hi=2000, required=False)
        if value is not None:
            out[key] = int(value)
    return out


def _payload(motion, override, targets):
    """One mode's numbers, with the spec's own overrides applied."""
    resolved = dict(motion)
    if override:
        resolved.update({key: value for key, value in override.items() if key != "easing"})
        if override.get("easing"):
            resolved["easing"] = override["easing"]["name"]
            resolved["easing_css"] = override["easing"]["css"]
        resolved["overridden"] = True
    total = (resolved["duration"] or 0) + min(max(0, targets - 1),
                                             max(1, resolved["staggerMax"]) - 1) * resolved["stagger"]
    resolved["total"] = total
    resolved["over_cap"] = bool(resolved.get("cap") and total > resolved["cap"])
    return resolved


def _groups(problems, raw, proposals_raw):
    declared = raw.get("groups")
    groups = []
    if declared is not None:
        if not isinstance(declared, list) or not declared:
            problems.add("groups", "must be a list of {id, name, order}")
            declared = []
        seen = set()
        for index, item in enumerate(declared):
            path = "groups[%d]" % index
            if not isinstance(item, dict):
                problems.add(path, "must be an object with id, name and order")
                continue
            gid = text(problems, path, item, "id")
            if gid is None:
                continue
            if gid in seen:
                problems.add("%s.id" % path, "duplicate group id %r" % gid)
                continue
            seen.add(gid)
            groups.append({
                "id": gid,
                "name": text(problems, path, item, "name") or gid,
                "order": num(problems, path, item, "order", required=False, default=index),
            })
        order = [group["id"] for group in groups]
        for index, prop in enumerate(proposals_raw):
            gid = prop.get("group") if isinstance(prop, dict) else None
            if gid is not None and gid not in order:
                problems.add("proposals[%d].group" % index,
                             "%r is not a declared group" % gid, "declared: %s" % ", ".join(order))
    else:
        seen = {}
        for prop in proposals_raw:
            gid = prop.get("group") if isinstance(prop, dict) else None
            if not gid:
                continue
            if gid not in seen:
                seen[gid] = len(seen)
                groups.append({"id": gid, "name": str(gid).replace("-", " ").title(),
                               "order": seen[gid]})
    groups.sort(key=lambda group: group["order"])
    return groups


def normalize(raw):
    if not isinstance(raw, dict):
        raise SpecError(["the spec must be a JSON object"])
    problems, page = tokens.parse(raw)
    proposals_raw = raw.get("proposals")
    if not isinstance(proposals_raw, list) or not proposals_raw:
        problems.add("proposals", "needs at least one proposal to show")
        proposals_raw = []
    page_mode = page["mode"]
    if page_mode not in MODES:
        problems.add("page.mode", "must be one of %s, got %r" % (", ".join(MODES), page_mode))
        page_mode = "medium"
    groups = _groups(problems, raw, proposals_raw)
    group_ids = [group["id"] for group in groups]

    proposals, seen_ids = [], set()
    for index, prop in enumerate(proposals_raw):
        path = "proposals[%d]" % index
        if not isinstance(prop, dict):
            problems.add(path, "must be an object")
            continue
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

        targets = []
        raw_targets = prop.get("targets")
        if not isinstance(raw_targets, list) or not raw_targets:
            problems.add("%s.targets" % path,
                         "name the blocks this motion moves, e.g. [\"hero\", \"cta\"]")
        else:
            for target in raw_targets:
                if not isinstance(target, str):
                    problems.add("%s.targets" % path, "every target must be a block id string")
                elif target not in page["block_ids"]:
                    problems.add("%s.targets" % path, "%r is not a block id in page.blocks" % target,
                                 "known ids: %s" % (", ".join(sorted(page["block_ids"]))))
                elif target not in targets:
                    targets.append(target)

        row = None
        row_id = prop.get("row")
        if row_id is not None:
            found = catalogue.find(row_id) if isinstance(row_id, str) else None
            if found is None:
                near = catalogue.suggest(str(row_id))
                problems.add("%s.row" % path, "%r is not a row in references/motion.md" % (row_id,),
                             "did you mean %s?" % ", ".join(near) if near else
                             "rows: %s" % ", ".join(catalogue.row_ids()))
            else:
                row = found["id"]
        override = _override(problems, "%s.motion" % path, prop.get("motion"), mode)
        if row is None:
            problems.add(path, "needs a row from references/motion.md, so every number on the "
                               "card comes from the skill; run `motion_preview.py rows` for the ids")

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
                exit_duration = num(problems, "%s.exit" % path, exit_raw, "duration",
                                    lo=0, hi=60000, required=False)
                exit_spec = {
                    "duration": int(exit_duration) if exit_duration is not None else None,
                    "easing": _easing(problems, "%s.exit.easing" % path, exit_raw.get("easing"), mode),
                    "from": parse_state(problems, "%s.exit.from" % path, exit_raw.get("from")),
                    "to": parse_state(problems, "%s.exit.to" % path, exit_raw.get("to")),
                }

        hold = num(problems, path, prop, "hold", lo=0, hi=20000, required=False, default=900)
        modes = {}
        if row:
            for each in MODES:
                resolved = catalogue.resolve(row, each, max(1, len(targets)))
                payload = _payload(resolved, override, max(1, len(targets)))
                payload["hold"] = int(hold)
                payload["exit"] = exit_spec or {
                    "duration": resolved["exit"], "easing": None, "from": {}, "to": {}}
                modes[each] = payload
        proposals.append({
            "id": pid, "name": name, "group": group, "row": row, "mode": mode,
            "why": prop.get("why"), "targets": targets, "modes": modes,
            "override": bool(override), "reduced": {"duration": reduced_ms},
        })

    if problems:
        raise SpecError(problems)

    for group in groups:
        group["proposals"] = [prop["id"] for prop in proposals if prop["group"] == group["id"]]
    page["mode"] = page_mode
    return {
        "title": raw.get("title") or ("%s - motion preview" % page["name"]),
        "summary": raw.get("summary"),
        "page": page,
        "groups": groups,
        "proposals": proposals,
    }
