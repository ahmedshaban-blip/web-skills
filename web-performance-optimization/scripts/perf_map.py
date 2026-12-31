#!/usr/bin/env python3
"""Map a web app's performance surface in one deterministic pass.

Compact JSON: framework, router, versions read from the manifest, pages with
their strategy and flags, site files, per-file signals the audit can prove, and
counts. It carries no threshold and no version of its own.
Usage: perf_map.py [--root .] [--out FILE]
"""
import argparse
import json
import os
import re
from pathlib import Path

from perf_rules import site, signals, walk


def manifest(root):
    path = root / "package.json"
    data = {}
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            data = {}
    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
    keep = ("next", "react", "react-dom", "vite", "webpack", "typescript")
    return deps, {k: deps[k] for k in keep if k in deps}


def detect(root, deps):
    if "next" in deps or list(root.glob("next.config.*")):
        return "next", ("app" if (root / "app").is_dir() else "pages")
    if "react" in deps:
        return "react", "router"
    if any(p.suffix == ".html" for p in walk(root)):
        return "html", "multi-page"
    return "unknown", ""


def next_pages(root, flavour):
    if flavour == "app":
        out = []
        for path in sorted((root / "app").rglob("page.*")):
            if path.suffix in {".js", ".jsx", ".ts", ".tsx"}:
                kept = [p for p in path.relative_to(root / "app").parts[:-1]
                        if not (p.startswith("(") and p.endswith(")"))]
                out.append(("/" + "/".join(kept) if kept else "/", path))
        return out
    base = root / "pages"
    out = []
    for path in sorted(base.rglob("*")) if base.is_dir() else []:
        parts = path.relative_to(base).parts
        if path.suffix not in {".js", ".jsx", ".ts", ".tsx"} or parts[0] == "api":
            continue
        if path.stem in {"_app", "_document", "_error"}:
            continue
        route = ("/" + "/".join(parts))[:-len(path.suffix)].replace("/index", "")
        out.append((route or "/", path))
    return out


PAGE_WORDS = {"page", "screen", "view"}


def stem_words(stem):
    """Split a file name into whole words: ProductPage, product-page and product_page agree."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", stem)
    return [word.lower() for word in re.split(r"[^A-Za-z0-9]+", spaced) if word]


def flat_pages(root, framework):
    out = []
    for path in walk(root):
        rel = path.relative_to(root).as_posix()
        if framework == "html" and path.suffix == ".html":
            out.append(("/" if rel == "index.html" else "/" + rel[:-5], path))
        elif framework == "react" and path.suffix != ".css" and (
                path.parent.name.lower() in {"pages", "routes", "views", "screens"}
                or PAGE_WORDS & set(stem_words(path.stem))):
            out.append(("", path))
    if framework == "react" and not out:
        entry = app_entry(root)
        if entry is not None:
            out.append(("/", entry))
    return out


MOUNT_RE = re.compile(r"createRoot\s*\(|hydrateRoot\s*\(|ReactDOM\.render\s*\(")


def app_entry(root):
    """The file a client-rendered app mounts: its root component.

    A Vite or CRA app has no route files, so the map found no page at all and a
    one-page audit had nothing to read. index.html mounts a module, that module
    imports the root component, and that component is the page.
    """
    html = root / "index.html"
    candidates = [root / "src" / "main.jsx", root / "src" / "main.tsx", root / "src" / "index.jsx",
                  root / "src" / "index.tsx", root / "src" / "main.js", root / "src" / "index.js"]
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
        for match in re.finditer(r"""import\s+\w+\s+from\s+["'](\./[^"']+)["']""", body):
            target = Path(os.path.normpath(str(candidate.parent / match.group(1))))
            for suffix in ("", ".jsx", ".tsx", ".js", ".ts"):
                resolved = Path(str(target) + suffix)
                if resolved.is_file():
                    return resolved
        return candidate
    return None


def strategy(text, framework):
    if framework != "next":
        return "client"
    if "use client" in text[:400]:
        return "client"
    if re.search(r"getServerSideProps|force-dynamic|no-store", text):
        return "dynamic"
    if re.search(r"revalidate|getStaticProps|generateStaticParams", text):
        return "static-or-revalidated"
    return "server"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(json.dumps({"error": "no such root: %s" % args.root}))
        return 1
    deps, versions = manifest(root)
    framework, router = detect(root, deps)
    files = list(walk(root))
    found = next_pages(root, router) if framework == "next" else flat_pages(root, framework)
    all_signals, pages = [], []
    for route, path in found:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="ignore")
        hits = signals(rel, text)
        all_signals.extend(hits)
        pages.append({"route": route, "file": rel, "lines": text.count("\n") + 1,
                      "strategy": strategy(text, framework),
                      "flags": sorted({hit["case"] for hit in hits})})
    seen = {page["file"] for page in pages}
    for path in files:
        rel = path.relative_to(root).as_posix()
        if rel not in seen:
            all_signals.extend(signals(rel, path.read_text(encoding="utf-8", errors="ignore")))
    info = site(root, files)
    report = {"root": str(root), "framework": framework, "router": router, "versions": versions,
              "pages": pages, "site": info, "signals": all_signals,
              "counts": {"pages": len(pages), "files": len(files), "signals": len(all_signals),
                         "third_party_hosts": len(info["third_party_hosts"])}}
    body = json.dumps(report, indent=1, sort_keys=True)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body + "\n", encoding="utf-8")
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
