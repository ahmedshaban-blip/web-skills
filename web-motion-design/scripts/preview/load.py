"""Read the spec file."""
import json

from .errors import SpecError


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as exc:
        raise SpecError(["%s: cannot read the spec (%s)" % (path, exc.strerror or exc)])
    except json.JSONDecodeError as exc:
        raise SpecError(["%s: not valid JSON at line %d column %d: %s"
                         % (path, exc.lineno, exc.colno, exc.msg)])
