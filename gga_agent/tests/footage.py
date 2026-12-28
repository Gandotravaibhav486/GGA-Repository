"""The learner on recorded footage with stand-in replies, no model: python gga_agent/tests/footage.py HOST_PROJECT DATA_DIR GAME...

Half of the replies are wrong on purpose: rules that crash, never end, are refused or claim nonsense must neither stop the learner nor get weight."""
import json
import re
import sys
import time
from pathlib import Path

HOST, DATA, GAMES = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:]
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[2])]
from sim import validator as V
from gga_agent import parliament as P

KEYS = dict(ArrowLeft="{v} * -1, None", ArrowRight="{v}, None", ArrowUp="None, {v} * -1", ArrowDown="None, {v}")
BROKEN = """```python
def rule_forever(o, state, keys, mouse):
    while True:
        pass
```
```python
def rule_crash(o, state, keys, mouse):
    return o.nothing, 1
```
```python
import os
def rule_refused(o, state, keys, mouse):
    return os.getpid(), 0
```
```python
def rule_nonsense(o, state, keys, mouse):
    return 55.0, -55.0
```
not code
"""


EVENTS = []
stage = lambda messages, think: 'reasoned' if think else 'repair' if len(messages) > 1 else 'draft'


def ask(messages, n, tokens, temperature, think):
    text = " ".join(c.get("text", "") for c in messages[0]["content"])
    if P.brief.EVENTS[:60] in text:
        EVENTS.append(stage(messages, think))
        return [dict(text="```python\ndef events(was, state, keys, mouse):\n    state.score += 0.1\n    if state.me is None:\n        state.dead = True\n```", tokens=1, seconds=0, finish="stop")]
    out = "".join(f"```python\ndef rule_{k}_{v}(o, state, keys, mouse):\n    if '{k}' in keys:\n        return {go.format(v=v)}\n    return None, None\n```\n" for k, go in KEYS.items() for v in (3, 5, 8))
    return [dict(text=out + (BROKEN if "THE PLAYER (o" in text else ""), tokens=1, seconds=0, finish="stop")]


for g in GAMES:
    d = json.loads((DATA / f"{g}.json").read_text())
    if any(m and m[0] for m in (d.get("truth") or {}).get("train", [])):               # [playing, score] per frame, kept beside the footage
        d["train"] = [dict(f, dead=not (m and m[0]), score=m and m[1]) for f, m in zip(d["train"], d["truth"]["train"])]
    info, t = dict(d["info"], width=d["size"][0], height=d["size"][1]), time.time()
    r = P.write(ask, info, d["train"], d["looks"], (DATA / f"{g}.jpg").read_bytes(), tune_s=5)
    test = V.judge(r["code"], d["test"], V.starts(d["test"], 0, len(d["test"])), d["size"])
    print(f"{g}: held back {r['score']} (constant velocity {r['cv']}), other recording {test['score']} ({test['cv']}), {test['ms']} ms a step, trusted {r['trusted']}: {r['why']}, {time.time() - t:.0f} s", flush=True)
    for n in P.NOTES:
        print("   ", {k: v for k, v in n.items() if k != "program"})
    P.NOTES.clear()
    if "dead" in d["train"][0]:      # footage that knows when runs ended: the model must be asked what ends a run, and its answer must get into programs
        assert {"draft", "repair", "reasoned"} <= set(EVENTS), f"never asked what ends a run: {EVENTS}"
        assert sum(c["stage"] == ("events repair 2" if P.FAST else "deep events") for c in r["log"]) >= (2 if P.FAST else 1), "the reasoned answer was not weighed"
        assert sum(bool(c.get("part")) for c in r["log"]) >= 2 and r["events_chars"] > 0, "the answer was lost"
        print("    asked what ends a run:", EVENTS)
    EVENTS.clear()
    assert "55.0" not in r["code"] and "while True" not in r["code"], "a broken rule was kept"
