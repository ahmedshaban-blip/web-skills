#!/usr/bin/env python3
"""Pre-flight: does this site's ad code carry the preventions?

One line per case in the audit's format, run before an integration is called
done and in audit mode as evidence. A FAIL is a cause of ads not showing, or a
change outside the ad surface, still open in the code.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE / "preflight_rules.json").read_text(encoding="utf-8"))
SKIP = re.compile(r"(^|/)(node_modules|\.git|\.next|dist|build|out|coverage|\.ads|vendor)/")
DEFAULT_PATH = r"\.(js|jsx|ts|tsx|mjs|cjs|html|vue|svelte|astro)$"
AD_CODE = re.compile(r"adsbygoogle|googletag|securepubads|gpt\.js|ezstandalone|_aps\b|adsCore|"
                     r"ads_core|ads-core|<amp-ad|doubleclick", re.I)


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
    if not scope:
        return True, "not run"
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


AD_SURFACE = re.compile(r"(^|/)(ads?|advert\w*)/|(^|/)(app-)?ads\.txt$")
def diff_guard(root, base):
    """Every change outside the ad surface is a defect, not a note."""
    out = subprocess.run(["git", "-C", str(root), "diff", "--numstat", base + "...HEAD"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        return ["L3 | FAIL | the diff guard could not read git: " + out.stderr.strip()[:120]]
    outside, problems = [], []
    for line in out.stdout.splitlines():
        added, deleted, path = line.split("\t", 2)
        if AD_SURFACE.search(path):
            continue
        outside.append(path)
        if deleted not in ("0", "-"):
            problems.append("L3 | FAIL | %s | a line was removed outside the ad surface" % path)
        elif added not in ("-",) and int(added) > 3:
            problems.append("L3 | FAIL | %s | %s added lines outside the ad surface" % (path, added))
    if len(outside) > 1:
        problems.append("L3 | FAIL | %s | more than one file outside the ad surface" % ", ".join(outside))
    if not problems:
        return ["L3 | PASS | %s | the change is ad code plus at most one connection point" % (", ".join(outside) or "no app file")]
    return problems
def main(argv=None):
    parser = argparse.ArgumentParser(description="Check a site for the causes of ads not showing.")
    parser.add_argument("--root", default=".", help="the site's root")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--only", default="", help="comma-separated case ids")
    parser.add_argument("--diff-guard", default="", help="a git ref: every change outside the ad surface fails")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    only = {part.strip() for part in args.only.split(",") if part.strip()}
    ad_files = [(path, rel) for path, rel in collect(root, DEFAULT_PATH)
                if AD_CODE.search(read(path))]
    if not ad_files:
        message = ("no ad integration in this project: nothing to pre-flight. "
                   "No AdSense, Ad Manager, Ezoic, APS or adsCore code was found, so every "
                   "case below would describe code that does not exist.")
        if args.json:
            print(json.dumps({"root": str(root), "failed": 0, "status": "no-integration",
                              "message": message, "rows": [], "diff_guard": []}, indent=2))
        else:
            print("NOT RUN | " + message)
        return 0

    rows, failed = [], 0
    for rule in RULES["rules"]:
        if only and rule["id"] not in only:
            continue
        ok, where = check(root, rule)
        severity = rule.get("severity", "fail")
        if not ok and severity == "fail":
            failed += 1
        rows.append({"id": rule["id"], "case": rule["case"],
                     "result": "PASS" if ok else ("FAIL" if severity == "fail" else "WARN"),
                     "where": where or "", "message": "" if ok else rule["message"], "source": rule["source"]})
    guard = diff_guard(root, args.diff_guard) if args.diff_guard else []
    failed += sum(1 for line in guard if "| FAIL |" in line)
    if args.json:
        print(json.dumps({"root": str(root), "failed": failed, "rows": rows, "diff_guard": guard}, indent=2))
    else:
        for row in rows:
            print(" | ".join(part for part in (row["id"], row["result"], row["where"], row["message"]) if part))
        for line in guard:
            print(line)
        print("")
        print("%d of %d cases fail" % (failed, len(rows)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
