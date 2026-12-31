#!/usr/bin/env python3
"""Map a web app's pages and routes in one deterministic pass.

Compact JSON out: framework, router, and per page the route, file, line count,
kind and ad-candidate flag. Usage: page_map.py [--root .] [--out FILE]
"""
import argparse, json, os, re, sys
from pathlib import Path

SKIP = {"node_modules", ".next", "dist", "build", "out", "coverage", ".git", "tests", "test",
        "__tests__", "e2e", "cypress", "stories", ".storybook", "generated", "api", ".agent", ".ads",
        ".claude", ".cursor", ".vscode", ".idea", ".cache", "tmp", ".tmp", "__pycache__"}
EXT = {".js", ".jsx", ".ts", ".tsx", ".html"}
NO_CONTENT = re.compile(r"(404|not[-_]?found|error|empty|loading|maintenance|thank[-_]?you|offline)", re.I)
DATA_ENTRY = re.compile(r"(checkout|payment|cart|verify|reset)", re.I)
AUTH = re.compile(r"(login|sign[-_]?in|sign[-_]?up|register)", re.I)
FEED = re.compile(r"(feed|list|blog|news|search|products|articles|posts)", re.I)
ROUTER_FILE = re.compile(r"(rout|app|main|index)\.(jsx?|tsx?)$", re.I)
ROUTES = [re.compile(r"""<Route[^>]*?path=["']([^"']+)["'][^>]*?(?:element=\{<|component=\{)(\w+)"""),
          re.compile(r"""path:\s*["']([^"']+)["'][^}]*?element:\s*<(\w+)""")]
IMPORT = re.compile(r"""import\s+(\w+)\s+from\s+["']([^"']+)["']""")

def walk(root):
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix in EXT and not (
                {p.lower() for p in path.relative_to(root).parts[:-1]} & SKIP):
            yield path

def detect(root):
    deps = {}
    manifest = root / "package.json"
    if manifest.is_file():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except ValueError:
            data = {}
        deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
    if "next" in deps or list(root.glob("next.config.*")):
        return "next", ("app" if (root / "app").is_dir() else "pages")
    if "react" in deps:
        return "react", "router"
    if any(p.suffix == ".html" for p in walk(root)):
        return "html", "multi-page"
    return "unknown", ""

def next_pages(root, flavour):
    pages = []
    if flavour == "app":
        for path in sorted((root / "app").rglob("page.*")):
            kept = [p for p in path.relative_to(root / "app").parts[:-1]
                    if not (p.startswith("(") and p.endswith(")"))]
            if path.suffix in EXT:
                pages.append(("/" + "/".join(kept) if kept else "/", path))
        return pages
    base = root / "pages"
    for path in sorted(base.rglob("*")) if base.is_dir() else []:
        parts = path.relative_to(base).parts
        if path.suffix not in EXT or path.stem in {"_app", "_document", "_error"} or parts[0] == "api":
            continue
        route = ("/" + "/".join(parts))[: -len(path.suffix)].replace("/index", "")
        pages.append((route or "/", path))
    return pages

def resolve(base):
    if base.suffix in EXT and base.is_file():
        return base
    for ext in sorted(EXT):
        if base.with_suffix(ext).is_file():
            return base.with_suffix(ext)
    return base / "index.js" if (base / "index.js").is_file() else None

def react_pages(root):
    pages, seen = [], set()
    for path in walk(root):
        if not ROUTER_FILE.search(path.name):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        imports = dict(IMPORT.findall(text))
        for pattern in ROUTES:
            for route, component in pattern.findall(text):
                target = imports.get(component, "")
                found = resolve(path.parent / target) if target.startswith(".") else None
                if found and found not in seen:
                    seen.add(found)
                    pages.append((route, found))
    for path in walk(root):
        if path not in seen and (path.parent.name.lower() in {"pages", "routes", "views"}
                                 or PAGE_WORDS & set(stem_words(path.stem))):
            pages.append(("", path))
    if not pages:
        entry = app_entry(root)
        if entry is not None:
            pages.append(("/", entry))
    return pages


PAGE_WORDS = {"page", "screen", "view"}
MOUNT_RE = re.compile(r"createRoot\s*\(|hydrateRoot\s*\(|ReactDOM\.render\s*\(")
ENTRY_FILES = ("src/main.jsx", "src/main.tsx", "src/index.jsx", "src/index.tsx",
               "src/main.js", "src/index.js")


def stem_words(stem):
    """Whole words only: ProductPage and product-page are pages, Review and Overview are not."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", stem)
    return [word.lower() for word in re.split(r"[^A-Za-z0-9]+", spaced) if word]


def app_entry(root):
    """The root component a client-rendered app mounts, when it has no route files.

    Without this a Vite app reports no page at all, or reports a generated HTML
    artifact as its one content page, and placement discovery lands on the wrong file.
    """
    html = root / "index.html"
    candidates = [root / name for name in ENTRY_FILES]
    if html.is_file():
        text = html.read_text(encoding="utf-8", errors="ignore")
        for match in re.finditer(r"""src=["']/?([^"']+\.(?:jsx?|tsx?))["']""", text):
            candidates.insert(0, root / match.group(1))
    for candidate in candidates:
        if not candidate.is_file():
            continue
        body = candidate.read_text(encoding="utf-8", errors="ignore")
        if not MOUNT_RE.search(body):
            continue
        for match in IMPORT.finditer(body):
            target = match.group(2)
            if not target.startswith("."):
                continue
            found = resolve(Path(os.path.normpath(str(candidate.parent / target))))
            if found is not None and found.is_file():
                return found
        return candidate
    return None

def html_pages(root):
    return [("/" if path.relative_to(root).as_posix() == "index.html"
             else "/" + path.relative_to(root).as_posix()[: -len(".html")], path)
            for path in walk(root) if path.suffix == ".html"]

def classify(name):
    if NO_CONTENT.search(name):
        return "no-content", False, "no content page: no ads at any level"
    if DATA_ENTRY.search(name):
        return "data-entry", False, "form or checkout: no ads at any level"
    if AUTH.search(name):
        return "auth", False, "auth page: a banner only at Intensive and Normal, by the level rule"
    if FEED.search(name):
        return "feed", True, "feed or list: an in-feed unit can fit"
    return "content", True, "content page"

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(json.dumps({"error": "no such root: %s" % args.root}))
        return 1

    framework, flavour = detect(root)
    if framework == "next":
        found = next_pages(root, flavour)
    elif framework == "react":
        found = react_pages(root)
    elif framework == "html":
        found = html_pages(root)
    else:
        found = []

    pages, seen = [], set()
    for route, path in found:
        if path in seen:
            continue
        seen.add(path)
        name = (route.strip("/").split("/")[-1] or "home") if framework == "next" and flavour == "app" else path.stem
        kind, candidate, reason = classify(name)
        data = path.read_bytes()
        pages.append({"page": name, "route": route, "file": path.relative_to(root).as_posix(),
                      "lines": data.count(b"\n") + (0 if data.endswith(b"\n") else 1),
                      "kind": kind, "candidate": candidate, "reason": reason})

    text = json.dumps({"root": args.root, "framework": framework, "router": flavour,
                       "scanned": sum(1 for _ in walk(root)), "pages": pages}, separators=(",", ":"))
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
    print(text)
    return 0

if __name__ == "__main__":
    sys.exit(main())
