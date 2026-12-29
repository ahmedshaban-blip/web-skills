"""Validation primitives: every problem names the field it is about."""
import difflib


class Problems(list):
    """A list of messages, with helpers that keep each one pointing at its field."""

    def add(self, path, message, hint=None):
        text = "%s: %s" % (path, message)
        if hint:
            text += " (%s)" % hint
        self.append(text)

    def suggest(self, path, key, known):
        near = difflib.get_close_matches(str(key), list(known), n=1, cutoff=0.6)
        if near:
            self.add(path, "unknown key %r" % key, "did you mean %r?" % near[0])
        else:
            self.add(path, "unknown key %r" % key, "allowed: %s" % ", ".join(known))


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def num(problems, path, obj, key, lo=None, hi=None, required=True, default=None):
    if not isinstance(obj, dict) or key not in obj or obj[key] is None:
        if required:
            problems.add("%s.%s" % (path, key) if path else key, "missing %r" % key)
        return default
    value = obj[key]
    if not is_number(value):
        problems.add("%s.%s" % (path, key), "must be a number, got %r" % (value,))
        return default
    if lo is not None and value < lo:
        problems.add("%s.%s" % (path, key), "must be >= %s, got %s" % (lo, value))
        return default
    if hi is not None and value > hi:
        problems.add("%s.%s" % (path, key), "must be <= %s, got %s" % (hi, value))
        return default
    return value


def text(problems, path, obj, key, required=True, default=None, choices=None):
    if not isinstance(obj, dict) or key not in obj or obj[key] is None:
        if required:
            problems.add("%s.%s" % (path, key), "missing %r" % key)
        return default
    value = obj[key]
    if not isinstance(value, str):
        problems.add("%s.%s" % (path, key), "must be a string, got %r" % (value,))
        return default
    if not value.strip():
        problems.add("%s.%s" % (path, key), "must not be empty")
        return default
    if choices and value not in choices:
        problems.add("%s.%s" % (path, key), "must be one of %s, got %r"
                     % (", ".join(choices), value))
        return default
    return value


def is_hex(value):
    if not isinstance(value, str) or not value.startswith("#"):
        return False
    body = value[1:]
    return len(body) in (3, 4, 6, 8) and all(ch in "0123456789abcdefABCDEF" for ch in body)


STATE_KEYS = ("opacity", "x", "y", "scale")


def parse_state(problems, path, raw):
    """A from/to state: opacity, x, y, scale. An empty state means "not stated"."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        problems.add(path, "must be an object with any of %s" % ", ".join(STATE_KEYS))
        return {}
    out = {}
    for key in raw:
        if key not in STATE_KEYS:
            problems.suggest(path, key, STATE_KEYS)
            continue
        value = raw[key]
        if not is_number(value):
            problems.add("%s.%s" % (path, key), "must be a number, got %r" % (value,))
            continue
        if key == "opacity" and not (0.0 <= value <= 1.0):
            problems.add("%s.opacity" % path, "must be between 0 and 1, got %s" % value)
            continue
        if key == "scale" and value <= 0:
            problems.add("%s.scale" % path, "must be greater than 0, got %s" % value)
            continue
        out[key] = float(value)
    return out
