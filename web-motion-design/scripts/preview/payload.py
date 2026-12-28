"""What the page's script needs: the spec, flattened, with every mode resolved."""


def groups_for(spec):
    if spec["groups"]:
        return spec["groups"]
    return [{"id": "all", "name": "Proposals", "order": 0,
             "proposals": [prop["id"] for prop in spec["proposals"]]}]


def payload(spec):
    data = {"page": {"name": spec["page"]["name"], "job": spec["page"].get("job"),
                     "mode": spec["page"]["mode"], "theme": spec["page"]["theme"]},
            "groups": [], "proposals": []}
    for group in groups_for(spec):
        data["groups"].append({"id": group["id"], "name": group["name"],
                               "proposals": group["proposals"]})
    for prop in spec["proposals"]:
        modes = {}
        for mode, motion in prop["modes"].items():
            modes[mode] = {
                "duration": motion.get("duration"), "stagger": motion.get("stagger", 0),
                "staggerMax": motion.get("staggerMax", 1), "hold": motion.get("hold", 900),
                "shape": motion.get("shape"), "props": motion.get("props"),
                "from": motion.get("from") or {}, "to": motion.get("to") or {},
                "easing": motion.get("easing_css"),
                "distance": motion.get("distance"),
                "angle": motion.get("angle"),
                "overshoot": motion.get("overshoot"),
                "drawable": bool(motion.get("drawable") or motion.get("overridden")),
                "exit": (motion.get("exit") or {}).get("duration"),
            }
        data["proposals"].append({
            "id": prop["id"], "name": prop["name"], "group": prop["group"],
            "row": prop["row"], "mode": prop["mode"], "targets": prop["targets"],
            "reduced": prop["reduced"]["duration"], "modes": modes,
        })
    return data
