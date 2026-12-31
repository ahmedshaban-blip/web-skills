#!/usr/bin/env python3
"""Audit a web project for motion that janks, shifts, leaks or ignores the user.

Zero dependencies. Reads files, never writes. Python 3.9+.

    python3 scripts/motion_audit.py src app
    python3 scripts/motion_audit.py . --strict --json
"""

import argparse
import json
import os
import re
import sys

CODE_EXT = {".css", ".scss", ".sass", ".less", ".html", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", ".nuxt", "out", "coverage", ".turbo", "vendor"}

LAYOUT_PROPS = [
    "width", "height", "top", "left", "right", "bottom", "margin", "padding",
    "gap", "font-size", "line-height", "border-width", "inset", "flex-basis",
]

# name -> (severity, message)
RULES = {
    "layout-property": ("high", "a layout property is animated; use transform or opacity, or FLIP"),
    "transition-all": ("high", "transition: all animates properties you did not choose; name them"),
    "smooth-scroll": ("high", "smooth scrolling is motion; gate it on prefers-reduced-motion"),
    "no-reduced-motion": ("high", "the project animates but never reads prefers-reduced-motion"),
    "outline-none": ("high", "focus ring removed; use :focus-visible with an outline"),
    "duration-literal": ("info", "duration literal; use a motion token"),
    "infinite-loop": ("info", "infinite animation; make sure it stops when content arrives"),
    "will-change": ("info", "will-change; keep it to the elements that animate and remove it after"),
    "filter-animated": ("medium", "a blur or backdrop filter is animated; it repaints every frame"),
}

TRANSITION_RE = re.compile(r"transition(?:-property)?\s*:\s*([^;}\n]+)")
KEYFRAMES_RE = re.compile(r"@keyframes\s+[\w-]+\s*\{", re.I)
JS_ANIMATE_RE = re.compile(r"\.animate\(|gsap\.|framer-motion|motion/react|useReducedMotion|animate\(")
DURATION_RE = re.compile(r"\b(\d*\.?\d+)(ms|s)\b|\bduration\s*:\s*(\d*\.?\d+)")
TIMER_CALL_RE = re.compile(r"(?:setTimeout|setInterval)\s*\(([^;]*)")
NAMED_MS_RE = re.compile(r"\b[A-Z][A-Z0-9_]{2,}\b|var\(--motion")
BARE_MS_RE = re.compile(r"\b(\d{2,4})\b")
REDUCED_RE = re.compile(r"prefers-reduced-motion|useReducedMotion|reducedMotion|matchMedia\(['\"]\(prefers-reduced-motion", re.I)
SMOOTH_GUARD_RE = re.compile(r"prefers-reduced-motion", re.I)


def code_files(roots):
    for root in roots:
        if os.path.isfile(root):
            yield root
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in sorted(filenames):
                if os.path.splitext(name)[1].lower() in CODE_EXT:
                    yield os.path.join(dirpath, name)


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def add(findings, path, line, rule, detail):
    severity, message = RULES[rule]
    findings.append({
        "file": path,
        "line": line,
        "rule": rule,
        "severity": severity,
        "message": message,
        "detail": detail.strip()[:160],
    })


def audit_file(path, text, findings):
    lines = text.splitlines()
    for index, line in enumerate(lines, 1):
        stripped = line.strip()

        if stripped.startswith("//") or stripped.startswith("*"):
            continue

        match = TRANSITION_RE.search(line)
        if match:
            value = match.group(1)
            if re.search(r"\ball\b", value):
                add(findings, path, index, "transition-all", stripped)
            for item in value.split(","):
                token = item.strip().split(" ")[0].strip().strip("'\"")
                for prop in LAYOUT_PROPS:
                    if token == prop or re.search(r"(?<![\w-])" + re.escape(prop) + r"\s*:", item):
                        add(findings, path, index, "layout-property", f"{prop}: {stripped}")
                        break
                else:
                    continue
                break
            if "blur(" in value or "backdrop-filter" in value:
                add(findings, path, index, "filter-animated", stripped)

        if re.search(r"scroll-behavior\s*:\s*smooth", line) or re.search(r"behavior\s*:\s*['\"]smooth['\"]", line):
            guarded = bool(SMOOTH_GUARD_RE.search(text))
            if not guarded:
                add(findings, path, index, "smooth-scroll", stripped)

        if re.search(r"outline\s*:\s*(none|0)\b", line):
            add(findings, path, index, "outline-none", stripped)

        if re.search(r"animation-iteration-count\s*:\s*infinite|animation:[^;\n]*\binfinite\b|repeat\s*:\s*Infinity", line):
            add(findings, path, index, "infinite-loop", stripped)

        if "will-change" in line:
            add(findings, path, index, "will-change", stripped)

        if re.search(r"filter\s*:\s*blur\(", line) or "backdrop-filter" in line:
            add(findings, path, index, "filter-animated", stripped)

    # duration literals, only in files that animate
    animates = bool(TRANSITION_RE.search(text) or KEYFRAMES_RE.search(text) or JS_ANIMATE_RE.search(text))
    if animates and not re.search(r"var\(--motion", text):
        for index, line in enumerate(lines, 1):
            if DURATION_RE.search(line) and not line.strip().startswith(("//", "*")):
                add(findings, path, index, "duration-literal", line.strip())

    # A stagger or delay handed to a timer is the same literal as one written in CSS,
    # and it is how a React list usually gets its stagger. Only the plausible motion
    # range counts, so setTimeout(fn, 0) and a 60-second poll stay quiet.
    for index, line in enumerate(lines, 1):
        if line.strip().startswith(("//", "*")):
            continue
        for match in TIMER_CALL_RE.finditer(line):
            arguments = match.group(1)
            if NAMED_MS_RE.search(arguments):
                continue
            if any(30 <= int(value) <= 2000 for value in BARE_MS_RE.findall(arguments)):
                add(findings, path, index, "duration-literal", line.strip())
                break


def main(argv=None):
    parser = argparse.ArgumentParser(description="Audit web motion for jank, shift, leaks and reduced-motion gaps.")
    parser.add_argument("paths", nargs="*", default=["."], help="files or directories to scan")
    parser.add_argument("--strict", action="store_true", help="exit 1 when any high-severity finding exists")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    parser.add_argument("--max", type=int, default=200, help="cap the findings printed (default 200)")
    args = parser.parse_args(argv)

    findings = []
    files = list(code_files(args.paths or ["."]))
    texts = {path: read(path) for path in files}

    for path, text in texts.items():
        audit_file(path, text, findings)

    animating = [
        path for path, text in texts.items()
        if TRANSITION_RE.search(text) or KEYFRAMES_RE.search(text) or JS_ANIMATE_RE.search(text)
    ]
    gated = any(REDUCED_RE.search(text) for text in texts.values())
    if animating and not gated:
        add(findings, animating[0], 0, "no-reduced-motion",
            f"{len(animating)} file(s) animate, none reads the setting")

    order = {"high": 0, "medium": 1, "info": 2}
    findings.sort(key=lambda f: (order[f["severity"]], f["file"], f["line"]))

    counts = {key: sum(1 for f in findings if f["severity"] == key) for key in order}
    summary = {
        "files_scanned": len(files),
        "files_animating": len(animating),
        "reduced_motion_handled": gated,
        "findings": len(findings),
        "by_severity": counts,
    }

    if args.json:
        print(json.dumps({"summary": summary, "results": findings[: args.max]}, indent=2))
    else:
        print(f"scanned {summary['files_scanned']} files, {summary['files_animating']} animate, "
              f"reduced motion {'handled' if gated else 'NOT handled'}")
        if findings:
            print(f"{'severity':9} {'file:line':38} {'rule':18} detail")
            for finding in findings[: args.max]:
                where = f"{finding['file']}:{finding['line']}" if finding["line"] else finding["file"]
                print(f"{finding['severity']:9} {where[:38]:38} {finding['rule']:18} {finding['detail']}")
        print(f"\n{counts['high']} high, {counts['medium']} medium, {counts['info']} info")

    if args.strict and counts["high"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
