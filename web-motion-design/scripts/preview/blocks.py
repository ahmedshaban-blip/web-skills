"""The page's blocks: what the frames draw, and the ids a proposal can move."""
from .fields import is_number

KINDS = ("nav", "heading", "text", "button", "card", "row", "chips", "field",
         "media", "stat", "badge", "divider", "space", "logo")


def parse(problems, raw_blocks):
    if not isinstance(raw_blocks, list) or not raw_blocks:
        problems.add("page.blocks", "needs at least one block to draw")
        return [], {"page"}
    out, ids = [], {"page"}
    for index, raw in enumerate(raw_blocks):
        path = "page.blocks[%d]" % index
        if not isinstance(raw, dict):
            problems.add(path, "must be an object with a \"kind\"")
            continue
        kind = raw.get("kind")
        if kind not in KINDS:
            problems.add("%s.kind" % path, "unknown block kind %r" % (kind,),
                         "allowed: %s" % ", ".join(KINDS))
            continue
        block_id = raw.get("id")
        if block_id is not None:
            if not isinstance(block_id, str) or not block_id.strip():
                problems.add("%s.id" % path, "must be a non-empty string")
                continue
            if block_id in ids:
                problems.add("%s.id" % path, "duplicate block id %r" % block_id)
                continue
            ids.add(block_id)
        out.append(dict(raw))
    return out, ids
