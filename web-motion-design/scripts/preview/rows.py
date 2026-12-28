"""The rows printed under a frame: the skill's numbers, nothing else."""


def _px(value):
    return ("%g" % value) + " px"


def _movement(motion):
    shape = motion["shape"]
    distance = motion["distance"]
    if shape in ("fade-slide", "slide", "thumb", "snap"):
        return "%s slide" % _px(distance if distance is not None else 16) if distance else "slide"
    if distance is None:
        return None
    return _px(distance) + (" rise" if shape in ("fade-rise", "fade-scale-rise") else "")


def rows(motion, targets):
    """Every value the card prints, each traceable to the skill's own table."""
    out = []
    if motion.get("row"):
        out.append(("Row", "<b>%s</b> · %s · %s" % (motion["row"], motion["mode"],
                                                    motion.get("interaction") or "")))
    if motion.get("pattern"):
        out.append(("Pattern", motion["pattern"]))
    if not motion["drawable"] and not motion.get("overridden"):
        out.append(("Enter", "not timed in %s mode" % motion["mode"]))
        out.append(("Skill", "&ldquo;%s&rdquo;" % motion["phrase"]))
        return out
    out.append(("Enter", "<b>%d ms</b>" % (motion["duration"] or 0)))
    exit_ms = (motion.get("exit") or {}).get("duration")
    out.append(("Exit", "%d ms" % exit_ms if exit_ms else "not stated for this row"))
    movement = _movement(motion)
    if movement:
        out.append(("Travel", movement))
    if motion.get("angle") is not None:
        out.append(("Turn", "<b>%g degrees</b> on rotateY, back to 0" % motion["angle"]))
    if motion.get("scale") is not None:
        out.append(("Scale", "%g to 1" % motion["scale"]))
    if motion["stagger"] and targets > 1:
        steps = min(max(0, targets - 1), max(1, motion["staggerMax"]) - 1)
        out.append(("Stagger", "<b>%d ms</b> between items, max %d (%d item%s, %d ms spread)"
                    % (motion["stagger"], motion["staggerMax"], targets,
                       "" if targets == 1 else "s", steps * motion["stagger"])))
    else:
        if targets == 1:
            out.append(("Stagger", "none, one element"))
        elif motion["stagger"]:
            out.append(("Stagger", "%d ms stated for this row, but this proposal moves one "
                        "element, so nothing staggers" % motion["stagger"]))
        else:
            out.append(("Stagger", "none, all %d together" % targets))
    out.append(("Easing", "%s · %s" % (motion["easing"], motion["easing_css"])))
    cap = motion.get("cap")
    if cap:
        verdict = ("over the %d ms cap by %d ms" % (cap, motion["total"] - cap)
                   if motion["over_cap"] else "within the %d ms cap" % cap)
        out.append(("Total", "<b>%d ms</b> · %s" % (motion["total"], verdict)))
    if motion.get("overridden"):
        out.append(("Spec", "this proposal overrides the skill's value on purpose"))
    out.append(("Skill", "&ldquo;%s&rdquo; · %s" % (motion["phrase"], motion.get("source", ""))))
    return out


def notes(motion):
    """What the card says about the skill's wording, honestly."""
    out = []
    if not motion["drawable"] and not motion.get("overridden"):
        out.append("references/motion.md times no motion for this row in %s mode: "
                   "\u201c%s\u201d. The card shows that wording instead of a number the build "
                   "would not use." % (motion["mode"], motion["phrase"]))
    if motion.get("easing_note"):
        out.append(motion["easing_note"])
    if motion.get("shape_note"):
        out.append(motion["shape_note"])
    if motion["over_cap"]:
        out.append("This sequence runs past the mode's own cap of %d ms, so the build should "
                   "shorten it." % motion["cap"])
    return out
