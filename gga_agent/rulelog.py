"""What becomes of every rule the model writes, one JSON line per event: only a record, nothing in the agent reads it, and a failure here changes nothing.

PARLIAMENT_RULES_LOG is the file to add to; without it nothing is written. PARLIAMENT_RULES_TEXT=0 leaves out names and code (held-out games: counts only)."""
import json
import os
import threading
import time
import zlib

PATH, TEXT = os.environ.get("PARLIAMENT_RULES_LOG", ""), os.environ.get("PARLIAMENT_RULES_TEXT", "1") != "0"
LOCK, BEGAN = threading.Lock(), time.time()


def key(rule):
    return f"{zlib.crc32(repr(tuple(rule)).encode()):08x}"


def add(what, **more):
    if not PATH:
        return
    try:
        with LOCK, open(PATH, "a") as f:
            f.write(json.dumps(dict(t=round(time.time() - BEGAN, 1), what=what, **more), default=str) + "\n")
    except Exception:
        pass


def written(kind, rules, why=None):
    """Rules of a reply; with `why` they were thrown away before being weighed."""
    if not PATH:
        return
    try:
        for r in rules:
            add("written" if why is None else "refused", kind=kind, id=key(r), **(dict(why=why) if why else {}), **(dict(name=r[0], code=r[1]) if TEXT else {}))
    except Exception:
        pass


def weighed(kinds, before, after, why, weights):
    """After each fit: which written rules are in use, with their weight, and why the others are not. before, after: {kind: rules}; why: {(kind, rule): reason}."""
    if not PATH:
        return
    try:
        for g in kinds:
            used = {r: round(float(w), 3) for r, w in zip(after.get(g, []), weights.get(g, []))}
            mine = lambda rs: [r for r in rs if r[1] is not None and not r[0].startswith("rule_measured_")]
            add("weighed", kind=g, used={key(r): used[r] for r in mine(used)},
                dropped={key(r): why.get((g, r), "passed over, reason not known") for r in mine(dict.fromkeys(before.get(g, []))) if r not in used})
    except Exception:
        pass
