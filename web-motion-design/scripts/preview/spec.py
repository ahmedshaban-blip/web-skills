"""Validate a whole spec and resolve every proposal in all three modes.

A proposal names a row of references/motion.md; its numbers come from that row
for each of the three modes, so switching a card's mode shows what the build
would use in that mode. A proposal may override a value on purpose, and the card
says so.
"""
from . import catalogue, tokens
from .errors import SpecError
from .spec_groups import parse as parse_groups
from .spec_proposal import parse as parse_proposal

MODES = catalogue.skill_tables.MODES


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
    groups = parse_groups(problems, raw, proposals_raw)
    group_ids = [group["id"] for group in groups]

    proposals, seen_ids = [], set()
    for index, prop in enumerate(proposals_raw):
        proposal = parse_proposal(problems, index, prop, page, page_mode, group_ids, seen_ids)
        if proposal is not None:
            proposals.append(proposal)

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
