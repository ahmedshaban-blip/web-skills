"""The page around the frames: groups, cards, the summary, and the payload."""
import json

from . import css_snippet, paths, rows, selection
from .render_blocks import esc, render_scene

MODES = ("calm", "medium", "bold")


def _swatches(colors):
    return "".join('<span class="sw" style="background:%s" title="%s %s"></span>'
                   % (colors[key], key, colors[key])
                   for key in ("surface", "surfaceAlt", "accent", "text", "muted", "border"))


def _numbers(motion, targets):
    return "".join("<dt>%s</dt><dd>%s</dd>" % (label, value)
                   for label, value in rows.rows(motion, targets))


def _notes(prop, motion):
    items = list(rows.notes(motion))
    items.append("Reduced motion: the same change in %d ms, no travel and no stagger - the "
                 "skill's own gate." % prop["reduced"]["duration"])
    return "".join('<p class="note">%s</p>' % esc(item) for item in items)


def render_panel(prop, mode):
    motion = prop["modes"].get(mode) or {}
    if not motion:
        return ""
    return ('<div class="panel" data-mode="%s">'
            '<dl class="nums">%s</dl>'
            '<details class="code"><summary>CSS, exactly these values</summary>'
            '<pre>%s</pre></details>%s</div>'
            % (mode, _numbers(motion, len(prop["targets"])),
               esc(css_snippet.snippet(prop, motion)), _notes(prop, motion)))


def render_card(index, prop, page):
    motion = prop["modes"].get(prop["mode"]) or {}
    seg = "".join('<button type="button" data-mode="%s" aria-pressed="%s">%s</button>'
                  % (mode, "true" if mode == prop["mode"] else "false", mode.capitalize())
                  for mode in MODES)
    why = '<p class="why">%s</p>' % esc(prop["why"]) if prop.get("why") else ""
    return (
        '<section class="card" data-proposal="%s" data-group="%s" data-mode="%s" '
        'data-chosen="false" data-shape="%s">'
        '<div class="card-head">'
        '<span class="idx">%02d</span><span class="card-title">%s</span>'
        '<span class="tag">%s</span>'
        '<label class="pick"><input type="checkbox" data-act="choose">'
        '<span class="tick" aria-hidden="true"></span><span class="pick-label">Chosen</span></label>'
        '<div class="card-modes"><span class="row-label">Mode</span>'
        '<div class="seg" role="group" aria-label="Mode for this card">%s</div></div>'
        '</div>'
        '%s<div class="stage"><div class="slot">%s</div></div>%s'
        '<div class="controls"><button type="button" data-act="replay">Replay</button>'
        '<span class="hint">%s</span></div>'
        '</section>'
        % (esc(prop["id"]), esc(prop["group"] or ""), prop["mode"], motion.get("shape", ""),
           index + 1, esc(prop["name"]), esc(prop["row"] or prop["id"]), seg, why,
           render_scene(page), "".join(render_panel(prop, mode) for mode in MODES),
           esc(motion.get("interaction") or "")))


def render_group(group, proposals, page):
    count = len(group["proposals"])
    return ('<section class="group" data-group="%s">'
            '<header class="group-head"><label class="pick"><input type="checkbox" '
            'data-act="choose-group"><span class="tick" aria-hidden="true"></span></label>'
            '<h2>%s</h2><span class="count" data-count="%d">0 / %d chosen</span>'
            '<span class="group-note">%s</span></header>'
            '<div class="cards">%s</div></section>'
            % (esc(group["id"]), esc(group["name"]), count, count,
               esc("each card shows the skill's own numbers for its mode"),
               "".join(render_card(index, prop, page)
                       for index, prop in enumerate(proposals) if prop["group"] == group["id"])))


def groups_for(spec):
    if spec["groups"]:
        return spec["groups"]
    return [{"id": "all", "name": "Proposals", "order": 0,
             "proposals": [prop["id"] for prop in spec["proposals"]]}]


def page_summary(spec):
    if spec.get("summary"):
        return spec["summary"]
    page = spec["page"]
    count = len(spec["proposals"])
    return ("%s%s · %d × %d · %d proposal%s in %d group%s. Every number on a card is read from "
            "the skill's own tables, never typed into the preview."
            % (page["name"], " - " + page["job"] if page.get("job") else "",
               page["viewport"]["width"], page["viewport"]["height"], count,
               "" if count == 1 else "s", len(groups_for(spec)),
               "" if len(groups_for(spec)) == 1 else "s"))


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


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def render(spec, template=None, styles=None, script=None):
    page = spec["page"]
    template = template if template is not None else _read(paths.TEMPLATE)
    styles = styles if styles is not None else _read(paths.STYLES)
    script = script if script is not None else _read(paths.SCRIPT)
    groups = groups_for(spec)
    cards = "".join(render_group(group, spec["proposals"], page) for group in groups)
    initial = selection.selection_text(spec, set(), {}, page["theme"])
    data = json.dumps(payload(spec), separators=(",", ":")).replace("</", "<\\/")
    out = template
    for token, value in (
            ("@@TITLE@@", esc(spec["title"])),
            ("@@SUMMARY@@", esc(page_summary(spec))),
            ("@@SWATCHES@@", _swatches(page["tokens"]["colors"])),
            ("@@GROUPS@@", cards),
            ("@@SPEC@@", data),
            ("@@INITIAL@@", esc(initial)),
            ("@@CSS@@", styles),
            ("@@JS@@", script),
            ("@@ACCENT@@", page["tokens"]["colors"]["accent"]),
            ("@@ACCENT_INK@@", page["tokens"]["colors"]["onAccent"]),
            ("@@FONT@@", '"%s", ui-sans-serif, system-ui, sans-serif' % page["tokens"]["family"]),
            ("@@VP_W@@", "%g" % page["viewport"]["width"]),
            ("@@VP_H@@", "%g" % page["viewport"]["height"]),
            ("@@THEME@@", page["theme"]),
            ("@@DIR@@", page["direction"]),
            ("@@DEFAULT_MODE@@", page["mode"]),
            ("@@COUNT@@", str(len(spec["proposals"]))),
            ("@@GROUP_COUNT@@", str(len(groups)))):
        out = out.replace(token, value)
    return out
