"""The rules measured on the film, their choice by one-second forecasts, and kinds without rules, on made-up films: python gga_agent/tests/moves.py HOST_PROJECT"""
import random
import sys
from pathlib import Path

HOST = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[2])]
import numpy as np                             # noqa: E402
from sim import brief, validator as V          # noqa: E402
from gga_agent import parliament as P          # noqa: E402

P.AHEAD, P.MEASURE, P.REST = True, True, True
assert "OTHERS" not in P.VOTE and "((rule_keep, 1.0),)" in P.VOTE, "run this with PARLIAMENT_REST on"


def film(move, n=900, seed=1, noise=0.0):
    """A player moved by move(x, y, vx, vy, keys), a rock that drifts, one that rests, and four rare things that drift."""
    rng, out, held, till = random.Random(seed), [], [], 0
    x, y, vx, vy = 300.0, 300.0, 0.0, 0.0
    for f in range(n):
        if f >= till:
            held, till = rng.choice([[], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowRight"], ["ArrowLeft"]]), f + rng.randint(4, 14)
        o = [[1, "k1", x + rng.uniform(-noise, noise), y, 20.0, 20.0, vx, vy], [2, "k2", 5.0 + 3 * f % 700, 50.0, 30.0, 30.0, 3.0, 0.0], [3, "k3", 500.0, 80.0, 30.0, 30.0, 0.0, 0.0]]
        o += [[10 + q, f"k{10 + q}", 20.0 + (f * 2 + 90 * q) % 700, 120.0 + 30 * q, 12.0, 12.0, 2.0, 0.0] for q in range(8)]
        out.append(dict(f=f, o=o, me=1, keys=list(held), mouse=None))
        x, y, vx, vy = move(x, y, vx, vy, held)
    return out


def walk(x, y, vx, vy, keys):                  # 12 px a frame, walls at 40 and 600
    vx = 12.0 * (("ArrowRight" in keys) - ("ArrowLeft" in keys))
    q = min(600.0, max(40.0, x + vx))
    return q, y, q - x, 0.0


def fly(x, y, vx, vy, keys):                   # friction, gravity, thrust
    vx, vy = .9 * vx + 1.5 * (("ArrowRight" in keys) - ("ArrowLeft" in keys)), .9 * vy + .5 - 2.6 * ("ArrowUp" in keys)
    return x + vx, y + vy, vx, vy


class Learner(P.Parliament):
    """The replies are the given rules, the same for every kind."""
    given = []

    def see(self, frames, looks, jpeg):
        old, brief.prompt = brief.prompt, lambda *a, **k: "\nGAME: x"
        try:
            super().see(frames, looks, jpeg)
        finally:
            brief.prompt = old

    def propose(self, g, first):
        assert first == (not any(s and not n.startswith(P.OWN_NAME) for n, s in self.rules[g])), "a measured rule must not pass for an answer"
        return self.given if g == "player" else []


def learner(F, given=()):
    Learner.given = list(given)
    return Learner(None, dict(width=720, height=640), F, [], b"")


def rule(name, key, vx):
    return name, f"def {name}(o, state, keys, mouse):\n    if '{key}' in keys:\n        return {vx}, None\n    return None, None"


def error(code, F):
    r = V.judge(code, F, V.starts(F, 0, len(F)), [720, 640])
    assert r["ok"] and not r["failed"], r
    return [m if m is None else round(m, 3) for m in V.medians(r["rows"], 2, 7, 0)]


# numbers, walls, and no push from a wall when the thing is a little beyond it
said = {}
for name, move in (("walk", walk), ("fly", fly)):
    p = learner(film(move, noise=.4 if move is walk else 0))
    said[name] = {n: s for n, s in p.measured["player"]}
    env = {}
    for s in said[name].values():
        exec(s, env)
    o = type("O", (), dict(x=300.0, y=300.0, vx=4.0, vy=-3.0))()
    vx, vy = env["rule_measured_x"](o, None, {"ArrowRight"}, None)[0], env["rule_measured_y"](o, None, {"ArrowUp"}, None)[1]
    real = (12.0, 0.0) if move is walk else (.9 * 4 + 1.5, .9 * -3 + .5 - 2.6)
    assert abs(vx - real[0]) < .35 and abs(vy - real[1]) < .35, (name, vx, vy, real, said[name])
    if move is walk:
        o.x = 598.0
        assert 1 < env["rule_measured_x"](o, None, {"ArrowRight"}, None)[0] < 3, said[name]
        o.x = 604.0
        assert abs(env["rule_measured_x"](o, None, {"ArrowRight"}, None)[0]) < 1e-9 and env["rule_measured_x"](o, None, {"ArrowLeft"}, None)[0] < -11, said[name]
    p.refit()
    new = film(move, seed=7)
    me, others = error(p.program(), new)
    base = V.judge(V.BASE, new, V.starts(new, 0, len(new)), [720, 640])
    assert me < (.15 if move is walk else .2 * base["cv"]) and others < .15, (name, me, others, base["cv"])      # flying: the speed at the start is a mean of 5 frames, so it lags
    print(name, "player off by", me, "widths, others", others, "(constant velocity", round(base["cv"], 2), "with a tenth of the mean)")

# rules that repeat each other must not push out the one that is needed
P.MEASURE = False
F, new = film(walk), film(walk, seed=7)
copies = [rule(f"rule_left_{i}", "ArrowLeft", -12.0 - i / 100) for i in range(6)] + [rule("rule_right", "ArrowRight", 12.0), rule("rule_wrong", "ArrowRight", -9.0)]
copies += [("rule_none", "def rule_none(o, state, keys, mouse):\n    return (None if keys else 0.0), None")]
p = learner(F, copies)
code = p.round(first=True)
names = [n for n, _ in p.rules["player"]]
assert sum(n.startswith("rule_left") for n in names) <= 1 and "rule_right" in names and "rule_wrong" not in names, names
assert error(code, new)[0] < .3, (names, error(code, new))
print("of six copies, one wrong rule and two right ones it uses", names)

# kinds nobody was asked about: drifting ones keep their speed, resting ones stay
P.MEASURE = True
p = learner(F)
p.refit()
rare = [g for g in ("k10", "k11", "k12", "k13", "k14", "k15", "k16", "k17") if g not in p.samples]
assert rare and not set(rare) & set(p.resting) and "k3" in p.resting, (rare, p.resting, list(p.samples))
r = V.judge(p.program(), new, V.starts(new, 0, len(new)), [720, 640])
assert np.median([a[2] for a in r["rows"] if a[0] in rare and a[7]]) < .1
print("ok")
