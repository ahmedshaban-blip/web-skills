"""check and build."""
import argparse
import os
import sys

from . import load, rows, spec as spec_module
from .errors import SpecError
from .paths import EXIT_BAD_SPEC
from .render_page import render


def build(spec_path, out_path, open_after=False, quiet=False):
    spec = spec_module.normalize(load.load(spec_path))
    page = render(spec)
    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(page)
    if not quiet:
        print("%s  (%d proposals, %d groups, %d bytes, no external requests)"
              % (out_path, len(spec["proposals"]), len(spec["groups"]) or 1, len(page)))
        print("open it: %s" % os.path.abspath(out_path))
    if open_after:
        import webbrowser
        webbrowser.open("file://" + os.path.abspath(out_path))
    return spec, page


def check(spec_path):
    """Print what each card will show, and every warning the skill's numbers raise."""
    spec = spec_module.normalize(load.load(spec_path))
    page = spec["page"]
    print("%s  %d x %d  mode %s  theme %s  %d blocks  %d proposals  %d groups"
          % (page["name"], page["viewport"]["width"], page["viewport"]["height"], page["mode"],
             page["theme"], len(page["blocks"]), len(spec["proposals"]),
             len(spec["groups"]) or 1))
    warnings = 0
    for index, prop in enumerate(spec["proposals"], 1):
        motion = prop["modes"][prop["mode"]]
        flat = " | ".join("%s: %s" % (label, value.replace("<b>", "").replace("</b>", ""))
                          for label, value in rows.rows(motion, len(prop["targets"])))
        print("\n%d. %s  (%s, %s)" % (index, prop["name"], prop["row"] or prop["id"], prop["mode"]))
        print("   moves: %s" % ", ".join(prop["targets"]))
        print("   %s" % flat)
        for note in rows.notes(motion):
            warnings += 1
            print("   ! %s" % note.replace("&ldquo;", '"').replace("&rdquo;", '"'))
    print("\n%s" % ("every proposal matches the skill's numbers" if not warnings
                    else "%d warning(s) above" % warnings))
    return spec


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="motion_preview",
        description="Draw proposed web motion as one self-contained HTML page.")
    sub = parser.add_subparsers(dest="cmd")

    build_cmd = sub.add_parser("build", help="write the preview page")
    build_cmd.add_argument("spec", help="the JSON description of the proposals")
    build_cmd.add_argument("-o", "--out", default="motion-preview.html",
                           help="where to write the page (default: motion-preview.html)")
    build_cmd.add_argument("--open", action="store_true", help="open it in a browser")
    build_cmd.add_argument("--quiet", action="store_true")

    check_cmd = sub.add_parser("check", help="validate the spec and print what it will show")
    check_cmd.add_argument("spec", help="the JSON description of the proposals")

    rows_cmd = sub.add_parser("rows", help="list the interaction rows a proposal can name")
    rows_cmd.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 0
    try:
        if args.cmd == "build":
            build(args.spec, args.out, open_after=args.open, quiet=args.quiet)
        elif args.cmd == "check":
            check(args.spec)
        else:
            from . import catalogue
            if args.json:
                import json
                print(json.dumps([{"id": row, "order": catalogue.find(row)["order"],
                                   "interaction": catalogue.find(row)["interaction"]}
                                  for row in catalogue.row_ids()], indent=1))
            else:
                for row in catalogue.row_ids():
                    found = catalogue.find(row)
                    print("%-32s %s" % (row, found["interaction"]))
    except SpecError as exc:
        sys.stderr.write("spec error:\n")
        for problem in exc.problems:
            sys.stderr.write("  %s\n" % problem)
        return EXIT_BAD_SPEC
    return 0


if __name__ == "__main__":
    sys.exit(main())
