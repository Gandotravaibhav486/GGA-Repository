"""The record of dropped rules: right reasons, and the same rules kept as without it: python gga_agent/tests/rulelog.py HOST_PROJECT [OLD_REPO, a copy from before the record]"""
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

LOG = Path(tempfile.mkdtemp()) / "rules.jsonl"
os.environ["PARLIAMENT_RULES_LOG"] = str(LOG)
HOST, OLD = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[2])]
from sim import brief                                      # noqa: E402
from gga_agent import parliament as P, rulelog             # noqa: E402
spec = importlib.util.spec_from_file_location("films", Path(__file__).with_name("moves.py"))
source = Path(spec.origin).read_text().split("# numbers, walls")[0]      # its films and rules, without its checks
films = {"__file__": spec.origin, "__name__": "films"}
exec(compile(source, spec.origin, "exec"), films)
film, walk, fly, rule = (films[k] for k in ("film", "walk", "fly", "rule"))

GOOD = [rule(f"rule_left_{i}", "ArrowLeft", -12.0 - i / 100) for i in range(6)] + [rule("rule_right", "ArrowRight", 12.0), rule("rule_wrong", "ArrowRight", -9.0), rule("rule_never", "KeyQ", 5.0)]
GOOD += [("rule_slow", "def rule_slow(o, state, keys, mouse):\n    while True:\n        pass")]
REPLY = "".join(f"```python\n{src}\n```\n" for _, src in GOOD) + "```python\ndef rule_broken(o, state, keys, mouse:\n    return 1\n```\n```python\ndef rule_file(o, state, keys, mouse):\n    return open('x').read(), None\n```\n"


def learn(M, F):
    """One round with fixed replies for the player and none for the rest; measured rules are off, or nothing is left to ask about. The one-second search gets all the time it wants: cut off by the clock, no two runs need agree."""
    M.MEASURE, M.AHEAD_S, old, brief.prompt = False, 600, brief.prompt, lambda *a, **k: "\nGAME: x"
    try:
        p = M.Parliament(lambda messages, *a: [dict(text=REPLY if "THE PLAYER" in messages[0]["content"][-1]["text"] else "")], dict(width=720, height=640), F, [], b"")
        return p, p.round(first=True)
    finally:
        brief.prompt = old


for name, move in (("walk", walk), ("fly", fly)):
    F = film(move)
    LOG.unlink(missing_ok=True)
    p, code = learn(P, F)
    lines = [json.loads(a) for a in LOG.read_text().splitlines()]
    refused = {a["name"]: a["why"] for a in lines if a["what"] == "refused"}
    assert refused == {"rule_broken": "the code does not parse", "rule_file": "it uses something that is not allowed", "rule_slow": "it crashes or is too slow"}, refused
    names = {a["id"]: a["name"] for a in lines if a["what"] == "written"}
    assert sorted(names.values()) == sorted(n for n, _ in GOOD if n != "rule_slow"), names
    last = [a for a in lines if a["what"] == "weighed" and a["kind"] == "player"][-1]
    used, dropped = {names[i]: w for i, w in last["used"].items()}, {names[i]: why for i, why in last["dropped"].items()}
    assert set(used) == {n for n, s in p.rules["player"] if s and not n.startswith(P.OWN_NAME)} and set(used) | set(dropped) == set(names.values()), (used, dropped)
    assert dropped["rule_never"] == "it never says anything" and dropped["rule_wrong"].startswith(("weight", "the forecast", "not among")), dropped
    assert sum(why == "it says the same as another rule" for why in dropped.values()) >= 3, dropped
    assert "passed over, reason not known" not in dropped.values(), dropped
    print(name, "kept", used, "dropped", dropped)
    if OLD:
        spec = importlib.util.spec_from_file_location("old_parliament", OLD / "gga_agent/parliament.py")
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        assert not hasattr(old, "rulelog")
        q, before = learn(old, F)
        assert before == code, "the record changes what is kept"
        print(name, "the same program, letter by letter, as without the record")

rulelog.PATH = "/nowhere/at/all.jsonl"                     # a record that cannot be written costs nothing
assert learn(P, F)[1] == code
rulelog.PATH, rulelog.TEXT = str(LOG), False
LOG.unlink()
learn(P, F)
assert "rule_" not in LOG.read_text() and "ArrowLeft" not in LOG.read_text(), "names or code although only counts were asked for"
print("ok")
