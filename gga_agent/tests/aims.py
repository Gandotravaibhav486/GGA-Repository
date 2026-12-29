"""What a press sets off and what is worth reaching, on made-up films: python gga_agent/tests/aims.py HOST_PROJECT"""
import os
import random
import sys
from pathlib import Path

HOST = Path(sys.argv[1]).resolve()
os.environ["PARLIAMENT_GOALS"] = "1"           # off unless asked for
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[2])]
from sim import brief, events as E, tune, validator as V      # noqa: E402
from gga_agent import aims, parliament as P                  # noqa: E402

SIZE, WAY = [900, 700], dict(ArrowLeft=(-40, 0), ArrowRight=(40, 0), ArrowUp=(0, -40), ArrowDown=(0, 40))


def film(n=1000, glide=False, gem="none", clock=False, seed=3):
    """A player that goes one square of 40 per press, two frames after it, in two frames; or, with glide, runs while a key is held.
    gem: "point" (touching it scores, and it is gone; the tracker keeps what it lost for some frames), "death" or "none". clock: the score runs on by itself."""
    rng, out, held, till, x, y, todo, score, dead = random.Random(seed), [], [], 5, 300.0, 300.0, [], 0, 0
    gx, gy, lost, nth = 420.0, 300.0, [], 100
    for f in range(n):
        if f >= till:
            held = [] if held else [rng.choice(list(WAY) + (["ArrowRight"] if x < gx else ["ArrowLeft"]) + (["ArrowDown"] if y < gy else ["ArrowUp"]))]
            till = f + (rng.randint(2, 4) if held else rng.randint(6, 9))
            if held and not glide:
                todo = [None, None, WAY[held[0]], WAY[held[0]]]
        out.append(dict(f=f, o=[[1, "k1", x, y, 38.0, 38.0, 0.0, 0.0], [nth, "k2", gx, gy, 30.0, 30.0, 0.0, 0.0], [9, "k9", 700.0, 80.0, 30.0, 30.0, 0.0, 0.0]] + [o for o, last in lost if f < last], me=1, keys=list(held), mouse=None,
                        score=(score + (f // 10 if clock else 0)) if f % 12 == 0 else None, dead=dead > 0))
        go = (todo.pop(0) if todo else None) if not glide else held and tuple(v / 4 for v in WAY[held[0]])
        if go:
            x, y = min(820.0, max(60.0, x + go[0] / (1 if glide else 2))), min(620.0, max(60.0, y + go[1] / (1 if glide else 2)))
        dead = max(0, dead - 1)
        if abs(x - gx) < 34 and abs(y - gy) < 34 and gem != "none" and not dead:
            lost, nth = [([nth, "k2", gx, gy, 30.0, 30.0, 0.0, 0.0], f + 6)], nth + 1
            if gem == "point":
                score, gx, gy = score + 1, 60.0 + 40 * rng.randint(0, 18), 60.0 + 40 * rng.randint(0, 13)
            else:
                dead, x, y, gx, gy = 30, 300.0, 300.0, 60.0 + 40 * rng.randint(0, 18), 60.0 + 40 * rng.randint(0, 13)
    return out


see = lambda F: [{o[0]: o for o in f["o"]} for f in F]
F = film(gem="point")
t = aims.taps(F, see(F))
assert t and all(abs(t["TAPS"][k][i] - WAY[k][i]) < 1 for k in t["TAPS"] for i in (0, 1)) and len(t["TAPS"]) == 4 and t["LASTS"] == 2, t
assert t["DELAY"] == 2, t
G = film(glide=True)
g = aims.taps(G, see(G))
print("a press moves the player a square: seen, with its delay;", "running while a key is held:", g and g["TAPS"])

assert aims.goals(F, see(F))[0] == ["k2"], aims.goals(F, see(F))
for kw in (dict(gem="none"), dict(gem="death"), dict(gem="none", clock=True), dict(gem="death", clock=True)):
    H = film(**kw)
    assert aims.goals(H, see(H))[0] == [], (kw, aims.goals(H, see(H)))
    print("no goal where", kw)

brief.prompt = lambda *a, **k: "\nGAME: x"


def program(F, taps=True, goals=True):
    p = P.Parliament(None, dict(width=SIZE[0], height=SIZE[1]), F, [], b"")
    p.taps, p.goals = p.taps if taps else None, p.goals if goals else []
    p.refit()
    return p, p.program()


def error(code, F, at):
    r = V.simulate(code, F, at, SIZE)
    assert r["ok"] and not r["errors"], r
    return sum(abs(e["1"][0] - F[s + 20]["o"][0][2]) + abs(e["1"][1] - F[s + 20]["o"][0][3]) for s, e in zip(at, r["ends"])) / len(at)


new, at = film(gem="point", seed=8), list(range(30, 960, 13))        # a film the program has not seen
(p, code), (q, plain) = program(F), program(F, taps=False)
a, b = error(code, new, at), error(plain, new, at)
assert p.tapping and not q.tapping and a < .35 * b, (a, b)
print(f"a second ahead on another film: {a:.1f} px off with taps, {b:.1f} without")
p2, _ = program(G)
assert not p2.tapping or error(p2.program(), film(glide=True, seed=8), at) <= error(program(G, taps=False)[1], film(glide=True, seed=8), at)
print("a game of held keys is not foreseen worse for it")

keys = "Arrow keys: ArrowLeft ArrowRight ArrowUp ArrowDown"
none = film(gem="none")
assert E.choice(program(none)[1], none, SIZE, keys) >= E.INERT          # keys that move the player are no reason by themselves
assert E.choice(program(F, goals=False)[1], F, SIZE, keys) >= E.INERT and E.choice(code, F, SIZE, keys) < .2
print("the check for a choice: refused without evidence of a goal, passed with it")
f, h = E.foresee(code, F, SIZE), E.foresee(program(F, goals=False)[1], F, SIZE)
assert f == h, (f, h)
print("goals do not count as foreseen points")
said = [v for _, v in tune.numbers(aims.constants(p.taps, p.goals))]
assert not said, said
print("the search for better numbers leaves what was measured alone")
