"""Who answers held keys, on made-up films: python gga_agent/tests/held.py HOST_PROJECT"""
import random
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
from gga_agent import held                                   # noqa: E402
from gga_agent.explore import holds                          # noqa: E402


def film(moves, keys=("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"), seed=1):
    """A thing "me" that moves(v, key) drives, whose number changes now and then, among things that go their own way."""
    rng, out, at = random.Random(seed), [], [400.0, 300.0]
    v, others = [0.0, 0.0], [[rng.uniform(0, 800), rng.uniform(0, 600), rng.uniform(-5, 5), rng.uniform(-5, 5)] for _ in range(12)]
    for key, h, s in holds(list(keys)):
        for k in [key] * h + [None] * s:
            v = moves(v, k)
            at = [a + b for a, b in zip(at, v)]
            for o in others:
                if rng.random() < .1:
                    o[2:] = rng.uniform(-5, 5), rng.uniform(-5, 5)
                o[0], o[1] = o[0] + o[2], o[1] + o[3]
            f = len(out)
            out.append(dict(f=f, me=None, keys=[k] if k else [], score=None, dead=False, o=[[f // 90, "me", *at, 30.0, 30.0, 0.0, 0.0]] + [[100 + i, f"x{i % 5}", *o[:2], 30.0, 30.0, 0.0, 0.0] for i, o in enumerate(others)]))
    return out


W = held.WAY
speed = lambda v, k: [6.0 * W[k][0], 6.0 * W[k][1]] if k else [0.0, 0.0]
push = lambda v, k: [.95 * v[i] + (.8 * W[k][i] if k else 0) for i in (0, 1)]
for name, moves in dict(speed=speed, push=push).items():
    f = film(moves)
    got = held.who(f)
    assert got and got[0] == "me", (name, held.evidence(f)[:3])
    pics = {d["f"]: f"picture {d['f']}" for d in f[-200:]}
    shown = held.shown(f, pics, "me")
    assert shown and all(box == tuple(f[int(p.split()[1])]["o"][0][2:6]) for p, box in shown)
    print("found:", name, got[1])
for seed in range(6):
    assert held.who(film(lambda v, k: [0.0, 0.0], seed=seed)) is None
    assert held.who(film(lambda v, k: [-4.0, 0.0], seed=seed)) is None
print("nobody is named when nothing answers, nor what drifts")
def jumps(seed):
    """What the tracker calls by one number jumps to a big thing whenever a key goes down."""
    f = film(lambda v, k: [0.0, 0.0], seed=seed)
    for d in f:
        if d["keys"]:
            w = W[d["keys"][0]]
            d["o"][0][2:6] = 400.0 + 90 * w[0], 300.0 + 90 * w[1], 200.0, 300.0
    return f


assert all(held.who(jumps(s)) is None for s in range(4))
print("a number that jumps to a thing of another size has not moved")
assert held.who([]) is None and held.shown([], {}, "me") == []
print("ok")
