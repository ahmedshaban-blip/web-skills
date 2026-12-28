"""The groups a spec declares, or the ones its proposals imply."""
from .fields import num, text


def parse(problems, raw, proposals_raw):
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
        first_seen = {}
        for prop in proposals_raw:
            gid = prop.get("group") if isinstance(prop, dict) else None
            if not gid:
                continue
            if gid not in first_seen:
                first_seen[gid] = len(first_seen)
                groups.append({"id": gid, "name": str(gid).replace("-", " ").title(),
                               "order": first_seen[gid]})
    groups.sort(key=lambda group: group["order"])
    return groups
