"""The plain text the summary copies, and the card's own label.

The same algorithm is in assets/preview.js, marked so the tests can compare the
two and catch a drift instead of shipping one.
"""
MODES = ("calm", "medium", "bold")


def card_label(index, prop, motion):
    """How one chosen proposal reads in the pasted text."""
    if motion.get("drawable") or motion.get("overridden"):
        timing = "%s, %d ms" % (motion["mode"].capitalize(), motion["duration"] or 0)
        if motion.get("angle") is not None:
            timing += ", %g degrees" % motion["angle"]
    else:
        timing = "%s, not timed" % motion["mode"].capitalize()
    return "%02d %s [%s] - %s" % (index, prop["name"], prop["row"] or prop["id"], timing)


def selection_text(spec, chosen, card_modes, theme):
    """The summary as plain text: grouped, one line per chosen proposal."""
    proposals = spec["proposals"]
    total = len(proposals)
    chosen_count = sum(1 for prop in proposals if prop["id"] in chosen)
    lines = ["web-motion-design - chosen proposals",
             "Page: %s%s" % (spec["page"]["name"],
                             " - " + spec["page"]["job"] if spec["page"].get("job") else ""),
             "Default mode: %s | Theme: %s | %d of %d chosen"
             % (spec["page"]["mode"], theme, chosen_count, total), ""]
    groups = spec["groups"] or [{"id": "all", "name": "Proposals",
                                 "proposals": [prop["id"] for prop in proposals]}]
    for group in groups:
        picked = [prop for prop in proposals
                  if prop["id"] in chosen and prop["id"] in group["proposals"]]
        if not picked:
            continue
        lines.append(group["name"])
        for prop in picked:
            index = proposals.index(prop) + 1
            mode = card_modes.get(prop["id"], prop["mode"])
            motion = dict(prop["modes"].get(mode) or {})
            motion["mode"] = mode
            lines.append("- " + card_label(index, prop, motion))
        lines.append("")
    if chosen_count < total:
        lines.append("Left out: %d of %d" % (total - chosen_count, total))
    elif total:
        lines.append("All %d chosen" % total)
    return "\n".join(lines).rstrip() + "\n"
