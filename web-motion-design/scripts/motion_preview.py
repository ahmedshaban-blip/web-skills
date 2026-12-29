#!/usr/bin/env python3
"""Draw proposed web motion as one self-contained HTML page.

    python3 scripts/motion_preview.py check assets/example-spec.json
    python3 scripts/motion_preview.py build assets/example-spec.json -o preview.html --open
    python3 scripts/motion_preview.py rows

Zero dependencies, Python 3.9+. The page it writes asks for nothing: no CDN, no
font, no image, no fetch.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from preview import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
