"""The mini page each card draws: the project's blocks, with the project's tokens."""
import html


def esc(value):
    return html.escape("" if value is None else str(value))


def _mid(block):
    return ' data-mid="%s"' % esc(block["id"]) if block.get("id") else ""


def _cls(kind, block):
    classes = ["b-" + kind]
    if block.get("grow"):
        classes.append("b-grow")
    return " ".join(classes)


def render_block(block):
    kind, mid = block["kind"], _mid(block)
    if kind == "nav":
        links = "".join('<span class="link">%s</span>' % esc(item)
                        for item in (block.get("links") or []))
        return ('<div class="%s"%s><span class="brand">%s</span><span class="links">%s</span>'
                '<span class="pill">%s</span></div>'
                % (_cls(kind, block), mid, esc(block.get("brand", "")), links,
                   esc(block.get("cta", ""))))
    if kind == "heading":
        return '<p class="%s t-display"%s>%s</p>' % (_cls(kind, block), mid, esc(block.get("text")))
    if kind == "text":
        return '<p class="%s t-body"%s>%s</p>' % (_cls(kind, block), mid, esc(block.get("text")))
    if kind == "button":
        variant = " ghost" if block.get("variant") == "ghost" else ""
        return '<div class="%s%s"%s>%s</div>' % (_cls(kind, block), variant, mid,
                                                 esc(block.get("label")))
    if kind == "card":
        rows = "".join('<div class="kv"><span class="t-body k">%s</span>'
                       '<span class="t-body">%s</span></div>'
                       % (esc(row.get("label")), esc(row.get("value")))
                       for row in (block.get("rows") or []) if isinstance(row, dict))
        return ('<div class="%s"%s><div class="hd"><span class="t-title">%s</span>'
                '<span class="spacer"></span><span class="t-label meta">%s</span></div>%s</div>'
                % (_cls(kind, block), mid, esc(block.get("title")), esc(block.get("meta")), rows))
    if kind == "row":
        return ('<div class="%s"%s><span class="dot"></span><div class="col">'
                '<span class="t-body">%s</span><span class="t-label sub">%s</span></div>'
                '<span class="t-body val">%s</span></div>'
                % (_cls(kind, block), mid, esc(block.get("title")), esc(block.get("meta")),
                   esc(block.get("value"))))
    if kind == "chips":
        active = block.get("active", 0)
        chips = "".join('<span class="chip t-label%s">%s</span>'
                        % (" on" if index == active else "", esc(item))
                        for index, item in enumerate(block.get("items") or []))
        return '<div class="%s"%s>%s</div>' % (_cls(kind, block), mid, chips)
    if kind == "field":
        return ('<div class="%s"%s><span class="t-label lab">%s</span>'
                '<span class="box t-body">%s</span></div>'
                % (_cls(kind, block), mid, esc(block.get("label")), esc(block.get("value"))))
    if kind == "media":
        play = '<span class="play"></span>' if block.get("video") else ""
        return ('<div class="%s"%s style="aspect-ratio:%g">%s</div>'
                % (_cls(kind, block), mid, block.get("ratio", 1.8), play))
    if kind == "stat":
        return ('<div class="%s"%s><span class="t-label cap">%s</span>'
                '<span class="t-display">%s</span></div>'
                % (_cls(kind, block), mid, esc(block.get("label")), esc(block.get("value"))))
    if kind == "badge":
        tone = " muted" if block.get("tone") == "muted" else ""
        return '<div class="%s%s"%s>%s</div>' % (_cls(kind, block), tone, mid,
                                                 esc(block.get("text")))
    if kind == "logo":
        size = block.get("size", 44)
        return ('<div class="%s"%s style="width:%gpx;height:%gpx"><i></i><b></b></div>'
                % (_cls(kind, block), mid, size, size))
    if kind == "divider":
        return '<div class="%s"%s></div>' % (_cls(kind, block), mid)
    if kind == "space":
        if block.get("grow"):
            return '<div class="b-space b-grow"%s></div>' % mid
        return ('<div class="b-space" style="height:%gpx"%s></div>'
                % (block.get("size", 12), mid))
    return ""


def frame_style(page):
    tokens = page["tokens"]
    colors = tokens["colors"]
    parts = ["--surface:%s" % colors["surface"], "--surface-alt:%s" % colors["surfaceAlt"],
             "--text:%s" % colors["text"], "--muted:%s" % colors["muted"],
             "--accent:%s" % colors["accent"], "--on-accent:%s" % colors["onAccent"],
             "--border:%s" % colors["border"], "--unit:%gpx" % tokens["space"],
             "--r-card:%gpx" % tokens["radii"]["card"], "--r-button:%gpx" % tokens["radii"]["button"]]
    for role, spec in tokens["type"].items():
        parts.extend(["--size-%s:%gpx" % (role, spec["size"]),
                      "--w-%s:%g" % (role, spec["weight"]),
                      "--lh-%s:%g" % (role, spec["height"]),
                      "--tr-%s:%gpx" % (role, spec["tracking"])])
    return ";".join(parts)


def render_scene(page):
    blocks = "".join(render_block(block) for block in page["blocks"])
    return ('<div class="frame" style="%s" dir="%s">'
            '<div class="chrome"><span class="dots"><i></i><i></i><i></i></span>'
            '<span class="url">%s</span></div>'
            '<div class="screen" data-mid="page">%s</div></div>'
            % (frame_style(page), page["direction"], esc(page["name"]), blocks))
