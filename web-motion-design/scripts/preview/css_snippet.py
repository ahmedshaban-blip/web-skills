"""The code block under a card: CSS with the skill's numbers, in longhand.

Every declaration is a longhand property. A custom property inside a shorthand
(`transition: opacity var(--t-enter)`) is not re-resolved by WebKit when the
variable changes, so a mode or speed switch moves the numbers and not the
motion. Longhands do not have that problem, and the preview's own stylesheet
follows the same rule.
"""

TRANSITION_SHAPES = ("fade-rise", "fade-slide", "slide", "fade-scale", "fade-scale-rise",
                     "fade", "press", "thumb", "snap", "crossfade", "scale-in")
ANIMATION_SHAPES = ("anim:shake", "anim:pop", "anim:sweep", "anim:pulse")
KEYFRAMES = {
    "anim:shake": ("mp-shake", "0%,100%{transform:translate3d(0,0,0)}"
                              "33%{transform:translate3d(-{d}px,0,0)}"
                              "66%{transform:translate3d({d}px,0,0)}"),
    "anim:pop": ("mp-pop", "0%{transform:scale(1)}55%{transform:scale(1.08)}100%{transform:scale(1)}"),
    "anim:sweep": ("mp-sweep", "0%{transform:translate3d(-100%,0,0)}100%{transform:translate3d(100%,0,0)}"),
    "anim:pulse": ("mp-pulse", "0%,100%{opacity:.45}50%{opacity:1}"),
}


def _selector(targets):
    return ",\n".join("." + target for target in targets) if targets else ".target"


def _keyframes(motion):
    shape = motion["shape"]
    if shape not in KEYFRAMES:
        return ""
    name, body = KEYFRAMES[shape]
    distance = int(motion.get("distance") or 4)
    body = body.replace("{d}", str(distance))
    return "\n\n@keyframes %s { %s }" % (name, body)


def snippet(prop, motion):
    """The CSS for one proposal in one mode."""
    head = "/* %s - %s, from %s */" % (prop["id"], motion["mode"], motion.get("source", ""))
    selector = _selector(prop["targets"])
    if not motion["drawable"] and not motion.get("overridden"):
        return ("%s\n/* nothing to write: %s */"
                % (head, "the skill times no motion for this row in %s mode" % motion["mode"]))
    if motion["shape"] in ANIMATION_SHAPES:
        name = KEYFRAMES[motion["shape"]][0]
        lines = [head, "%s {" % selector,
                 "  animation-name: %s;" % name,
                 "  animation-duration: %dms;" % (motion["duration"] or 0),
                 "  animation-timing-function: %s;" % motion["easing_css"],
                 "  animation-fill-mode: both;",
                 "  animation-delay: 0ms;"]
        if motion["stagger"]:
            lines.append("  /* stagger: %dms between items, max %d */"
                         % (motion["stagger"], motion["staggerMax"]))
        lines.append("}")
        return "\n".join(lines) + _keyframes(motion)

    if motion["shape"] in ("fade-rise", "fade-scale-rise") and motion["row"] in (
            "expand-collapse", "accordion-disclosure"):
        return "\n".join([
            head,
            "%s {" % selector,
            "  display: grid;",
            "  grid-template-rows: 0fr;",
            "  transition-property: grid-template-rows;",
            "  transition-duration: %dms;" % (motion["duration"] or 0),
            "  transition-timing-function: %s;" % motion["easing_css"],
            "  transition-delay: 0ms;",
            "}",
            "%s[data-open] { grid-template-rows: 1fr; }" % selector.split(",")[0].strip(),
        ])

    props = motion.get("props") or "opacity, transform"
    lines = [head, "%s {" % selector,
             "  transition-property: %s;" % props,
             "  transition-duration: %dms;" % (motion["duration"] or 0),
             "  transition-timing-function: %s;" % motion["easing_css"],
             "  transition-delay: 0ms;", "}"]
    if motion["stagger"]:
        lines.extend(["",
                      "/* stagger: %dms between items, max %d - the index is already in the markup */"
                      % (motion["stagger"], motion["staggerMax"]),
                      "%s { transition-delay: calc(min(var(--i, 0), %d) * %dms); }"
                      % (selector.split(",")[0].strip(), max(0, motion["staggerMax"] - 1),
                         motion["stagger"])])
    lines.extend(["", "/* reduced motion: the same change in 1ms, no travel, no stagger */",
                  "@media (prefers-reduced-motion: reduce) {",
                  "  %s { transition-duration: 1ms; transition-delay: 0ms; }"
                  % selector.split(",")[0].strip(),
                  "}"])
    return "\n".join(lines)
