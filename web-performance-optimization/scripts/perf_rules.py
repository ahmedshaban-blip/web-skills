"""The rules perf_map.py applies: which files to read, which signals to report.

No threshold, no version, no network. A signal is a lead for the audit, never a
finding: the audit proves it before it goes in the report.
"""
import re
from pathlib import Path

SKIP = {"node_modules", ".next", "dist", "build", "out", "coverage", ".git", "tests", "test",
        "__tests__", "e2e", "cypress", "stories", ".storybook", "generated", ".perf", ".turbo",
        "public", "vendor", ".agent", ".claude", ".cursor", ".vscode", ".idea", ".cache", "tmp",
        ".tmp", ".venv", "venv", "__pycache__"}
EXT = {".js", ".jsx", ".ts", ".tsx", ".html", ".css"}
HEAVY = ("moment", "lodash", "chart.js", "three", "rxjs", "antd", "@mui/material", "jquery",
         "gsap", "pdfjs-dist", "monaco-editor", "firebase")
RUM = ("web-vitals", "@vercel/speed-insights", "@vercel/analytics", "reportWebVitals")
THIRD = re.compile(r"""(?:src|href)=["']https?://([^/"']+)""")
IMG = re.compile(r"<img\b[^>]*>", re.I)
RULES = [
    (r"""from\s+["'](?:%s)(?:/[^"']*)?["']""" % "|".join(re.escape(x) for x in HEAVY),
     "J6", "a heavy import: check its bytes in the build output"),
    (r"""addEventListener\s*\(\s*["'](?:scroll|resize|wheel|touchmove)""",
     "R7", "a scroll or resize listener: check passive and the work per event"),
    (r"\.map\s*\(", "R10", "a list render: check the row count and whether it is windowed"),
    (r"<(?:video|iframe)\b", "R12", "a video or embed: check what it loads before interaction"),
    (r"prefetch\s*=\s*\{?\s*false", "F7", "a link with prefetch off: check the navigation pattern"),
]


def walk(root):
    """Every source file the audit may read, sorted, skipping what is not source."""
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix in EXT and not (
                {p.lower() for p in path.relative_to(root).parts[:-1]} & SKIP):
            yield path


def signals(rel, text):
    """The leads in one file, each with the case it feeds and a line when there is one."""
    out = []

    def add(case, hint, at=-1):
        out.append({"case": case, "file": rel,
                    "line": text[:at].count("\n") + 1 if at >= 0 else 0, "hint": hint})

    def n(pattern):
        return len(re.findall(pattern, text))

    if n(r"setInterval\s*\(") > n(r"clearInterval\s*\("):
        add("M2", "an interval with no matching clear in this file", text.find("setInterval"))
    if n(r"addEventListener\s*\(") > n(r"removeEventListener\s*\("):
        add("M1", "a listener with no matching removal in this file", text.find("addEventListener"))
    if n(r"useEffect\s*\(") > n(r"return\s*(?:\(\s*\)\s*=>|function)"):
        add("M6", "an effect with no cleanup in this file", text.find("useEffect"))
    if "fetch(" in text and "useEffect" in text and "AbortController" not in text:
        add("A8", "a fetch inside an effect with no cancel signal", text.find("fetch("))
    if "setInterval" in text and "fetch(" in text:
        add("A4", "a timer in a file that also fetches: check the poll period", text.find("setInterval"))
    tags = IMG.findall(text)
    if any("width" not in tag and "aspect" not in tag for tag in tags):
        add("I3", "an image with no width: check its height and aspect ratio", text.find("<img"))
    if any("loading=" not in tag and "fetchpriority" not in tag for tag in tags):
        add("I4", "an image with no loading or priority attribute", text.find("<img"))
    for pattern, case, hint in RULES:
        hit = re.search(pattern, text, re.I)
        if hit:
            add(case, hint, hit.start())
    return out


def site(root, files):
    """The site-level files and hosts, which no single page owns."""
    bodies = {p: p.read_text(encoding="utf-8", errors="ignore") for p in files}
    hosts = set()
    for path, text in bodies.items():
        if path.suffix != ".css":
            hosts.update(THIRD.findall(text))
    workers = [root / "public" / "sw.js", root / "public" / "service-worker.js", root / "sw.js"]
    headers = [root / "vercel.json", root / "netlify.toml", root / "public" / "_headers",
               root / "staticwebapp.config.json"]
    configs = sorted(root.glob("next.config.*")) + sorted(root.glob("vite.config.*"))
    return {
        "service_worker": next((p.relative_to(root).as_posix() for p in workers if p.is_file()), ""),
        "header_files": [p.relative_to(root).as_posix() for p in headers if p.is_file()],
        "config_files": [p.relative_to(root).as_posix() for p in configs],
        "source_maps": any(re.search(r"productionBrowserSourceMaps|sourcemap\s*:\s*true|devtool", t)
                           for t in bodies.values()),
        "rum": any(lib in t for t in bodies.values() for lib in RUM),
        "third_party_hosts": sorted(hosts)[:12],
    }
