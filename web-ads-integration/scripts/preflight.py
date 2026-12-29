#!/usr/bin/env python3
"""Pre-flight: does this site's ad code carry the preventions?

Run it before an integration is called done, and in audit mode as evidence. One
line per case in the audit's format. A FAIL is a cause of ads not showing that
is still open in the code; a WARN is a check the code cannot settle alone. The
case ids are the ones in references/no-show.md.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE / "preflight_rules.json").read_text(encoding="utf-8"))
SKIP = re.compile(r"(^|/)(node_modules|\.git|\.next|dist|build|out|coverage|\.ads|vendor)/")
DEFAULT_PATH = r"\.(js|jsx|ts|tsx|mjs|cjs|html|vue|svelte|astro)$"


def read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def collect(root, pattern):
    rx = re.compile(pattern)
    found = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if SKIP.search("/" + rel) or not rx.search(rel):
            continue
        found.append((path, rel))
    return found


def hits(files, pattern):
    rx = re.compile(pattern)
    for path, rel in files:
        for number, line in enumerate(read(path).splitlines(), 1):
            if rx.search(line):
                yield rel, number, line.strip()


def scoped(root, rule, key="path"):
    files = collect(root, rule.get(key, DEFAULT_PATH))
    if "exclude" in rule:
        files = [(path, rel) for path, rel in files if not re.search(rule["exclude"], rel)]
    return files


def check(root, rule):
    scope = scoped(root, rule)
    kind = rule["kind"]
    if kind == "need":
        for pattern in rule["patterns"]:
            if not any(True for _ in hits(scope, pattern)):
                return False, None
        return True, None
    if kind == "need_any":
        if not any(True for pattern in rule["patterns"] for _ in hits(scope, pattern)):
            return False, None
        return True, None
    if kind == "avoid":
        for rel, number, _ in hits(scope, "|".join("(?:%s)" % p for p in rule["patterns"])):
            return False, "%s:%d" % (rel, number)
        return True, None
    if kind == "order":
        first, second = (re.compile(p) for p in rule["patterns"])
        for path, rel in scope:
            body = read(path)
            before, after = first.search(body), second.search(body)
            if before and after and after.start() < before.start():
                return False, rel
        return True, None
    if kind == "exists":
        return any(root.rglob(rule["patterns"][0])), None
    if kind == "one_of":
        used = sorted({p for p in rule["patterns"] if any(True for _ in hits(scope, p))})
        return len(used) <= 1, ", ".join(used) or None
    if kind == "when":
        if not any(True for _ in hits(scoped(root, rule, "when_path"), rule["when_pattern"])):
            return True, "not run"
        then = scoped(root, rule, "then_path")
        for pattern in rule["patterns"]:
            if not any(True for _ in hits(then, pattern)):
                return False, None
        return True, None
    raise SystemExit("unknown rule kind: " + kind)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check a site for the causes of ads not showing.")
    parser.add_argument("--root", default=".", help="the site's root")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--only", default="", help="comma-separated case ids")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    only = {part.strip() for part in args.only.split(",") if part.strip()}
    rows, failed = [], 0
    for rule in RULES["rules"]:
        if only and rule["id"] not in only:
            continue
        ok, where = check(root, rule)
        severity = rule.get("severity", "fail")
        if not ok and severity == "fail":
            failed += 1
        rows.append({
            "id": rule["id"],
            "case": rule["case"],
            "result": "PASS" if ok else ("FAIL" if severity == "fail" else "WARN"),
            "where": where or "",
            "message": "" if ok else rule["message"],
            "source": rule["source"],
        })
    if args.json:
        print(json.dumps({"root": str(root), "failed": failed, "rows": rows}, indent=2))
    else:
        for row in rows:
            print(" | ".join(part for part in (row["id"], row["result"], row["where"], row["message"]) if part))
        print("")
        print("%d of %d cases fail" % (failed, len(rows)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
