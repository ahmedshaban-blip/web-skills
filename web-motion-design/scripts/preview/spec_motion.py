"""One proposal's motion: the easing names, the spec's overrides, and one mode."""
from . import catalogue
from .fields import num, parse_state

MOTION_KEYS = ("duration", "easing", "from", "to", "stagger", "staggerMax")


def easing(problems, path, raw):
    """An easing name from the skill's table, or a cubic-bezier written out."""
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


def override(problems, path, raw):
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
    named = easing(problems, "%s.easing" % path, raw.get("easing"))
    if named:
        out["easing"] = named
    for key in ("from", "to"):
        if raw.get(key) is not None:
            out[key] = parse_state(problems, "%s.%s" % (path, key), raw.get(key))
    for key in ("stagger", "staggerMax"):
        value = num(problems, path, raw, key, lo=0, hi=2000, required=False)
        if value is not None:
            out[key] = int(value)
    return out


def payload(motion, override_spec, targets):
    """One mode's numbers, with the spec's own overrides applied."""
    resolved = dict(motion)
    if override_spec:
        resolved.update({key: value for key, value in override_spec.items() if key != "easing"})
        if override_spec.get("easing"):
            resolved["easing"] = override_spec["easing"]["name"]
            resolved["easing_css"] = override_spec["easing"]["css"]
        resolved["overridden"] = True
    total = (resolved["duration"] or 0) + min(max(0, targets - 1),
                                             max(1, resolved["staggerMax"]) - 1) * resolved["stagger"]
    resolved["total"] = total
    resolved["over_cap"] = bool(resolved.get("cap") and total > resolved["cap"])
    return resolved
