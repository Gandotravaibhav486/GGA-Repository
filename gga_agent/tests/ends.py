"""What runs out and ends that never happened, on made-up films, no model: python gga_agent/tests/ends.py HOST_PROJECT"""
import sys
from pathlib import Path

HOST = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[2])]
import numpy as np
from sim import events as E
from sim.join import join
from sim.validator import BASE
from gga_agent import ends as M
from gga_agent import parliament as P

rng = np.random.default_rng(0)


def game(runs=6, cost=2, idle=0.0, seed=0):
    """Runs of a game in which every key press costs battery; a pack refills it now and then. The run ends at 0."""
    g, film, levels, f = np.random.default_rng(seed), [], {}, 0
    for _ in range(runs):
        left, x = 40.0, 300.0
        while left > 0:
            f += 1
            press = f % 8 == 0 and g.random() > idle
            film.append(dict(f=f, o=[[1, "k1", x, 300.0, 30.0, 30.0, 0.0, 0.0]], me=1, keys=["ArrowRight"] if press else [], mouse=None, dead=False, score=0))
            if f % 12 == 0:
                levels[f] = left
            if press:
                left, x = left - cost, x + 1
                left += 14 if g.random() < .04 else 0
        for _ in range(25):
            f += 1
            film.append(dict(film[-1], f=f, keys=[], dead=True))
    return film, levels


film, levels = game(idle=.4)
slips = dict(levels)
for f in list(slips)[7::17]:
    slips[f] = 40.0 if slips[f] < 20 else 3.0                  # misread
m = M.Meter("Battery", slips).fit(film)
print(f"drain {m.rate:.3f} a frame, {m.cost:.2f} a press; explains {m.explains:.0%} of ends")
assert m.known() and abs(m.cost - 2) < .4 and m.rate < .03 and m.explains >= .8
other, seen = game(seed=1, idle=.3)
n = M.Meter("Battery", seen)
n.rate, n.cost = m.rate, m.cost
code = join(BASE, M.ruled(M.NOTHING, m))
got, was = E.foresee(code, n.add(other), [640, 480]), E.foresee(BASE, other, [640, 480])
print("another film: foreseen", got["caught"], "of", got["ends"], "false", got["false"], "of", got["calm"], "| without the meter", was["caught"])
n.cost, n.rate = 2.0, 0.0                                  # the game's own rule: refills come by chance, so even that is wrong now and then
best = E.foresee(join(BASE, M.RULE.replace("written_events(was, state, keys, mouse)", "pass") % dict(rate=0.0, cost=2.0, floor=0.0)), n.add(other), [640, 480])
assert got["caught"] >= .8 * got["ends"] and got["false"] <= best["false"] + 2 and was["caught"] == 0, best

# ends that have nothing to do with it: the rule must not end runs then
half = [dict(d, dead=bool(d["dead"]) or 100 <= d["f"] % 160 < 110) for d in film if d["f"] < 900]
u = M.Meter("Energy", {f: 30 + 5 * np.sin(f) for f in range(12, 900, 12)}).fit(half)
assert u.floor == -1.0

# what the planner gets is what programs learned from
last = [f for f in m.levels if f < film[99]["f"]][-1]
assert abs(M.carry(film[:100], [last, m.levels[last], m.rate, m.cost])[-1]["o"][-1][4] - m.along(film[:100])[-1]) < .02
assert M.carry(film[:400], [12, 5.0, 0, 0])[-1]["o"][-1][0] != M.METER         # too old to be of use

# replies
assert M.named('{"name": "Battery", "shown": "number"}') == ("Battery", "number") and M.named('{"name": null, "shown": null}') is None
assert M.amount('{"left": "12 / 50"}') == 12 and M.amount('{"left": null}') is None and M.amount('{"left": true}') is None

# the model never sees the rule that is put around its events(), and never has to repeat it
P.meter, sent = lambda: m, []


def ask(messages, n, tokens, temperature, think):
    text = str(messages)
    if "def events(was" not in text or "small Python simulator" not in text and "rules by which" in text:
        return [dict(text="```python\ndef rule_right(o, state, keys, mouse):\n    return (1.0, 0.0) if keys else (None, None)\n```", tokens=1, seconds=0, finish="stop")]
    sent.append(messages)
    return [dict(text="```python\ndef events(was, state, keys, mouse):\n    state.score += 0.1\n```", tokens=1, seconds=0, finish="stop")]


wide = [dict(d, o=[[1, "k1", 100.0 + 3 * (i % 160), 300.0, 30.0, 30.0, 3.0, 0.0]]) for i, d in enumerate(m.add(film)[:900])]
wide = [dict(d, o=d["o"] + [o for o in e["o"] if o[0] == M.METER]) for d, e in zip(wide, m.add(film))]
blank = M.cv2.imencode(".jpg", np.zeros((480, 640, 3), np.uint8))[1].tobytes()
r = P.write(ask, dict(description="Move on before the battery is empty.", controls="Arrow keys.", width=640, height=480), wide, {"k1": (30, 30, (9, 9, 9))}, blank, tune_s=1)
assert sent and all('WHAT RUNS OUT: "Battery"' in str(a) for a in sent) and not any("written_events" in str(a) for a in sent)
assert any(len(a) > 1 for a in sent) and "written_events" in r["code"] and r["code"].count("def written_events") == 1
print("chosen:", r["chosen"], r["why"])

# ends that never happened
back = rng.integers(0, 255, (200, 320)).astype(np.int16)


def picture(f, starts, over):
    im = back.copy()
    s = max((a for a in starts if a <= f), default=0)
    im[20:60, (f - s) % 280:(f - s) % 280 + 40] = 255            # something crosses the picture and begins anew with each run
    im[80:120, 40 + (f - s) // 3 % 200:80 + (f - s) // 3 % 200] = 0
    return 255 - im if any(a <= f < b for a, b in over) else im


true, false = [(150, 170), (400, 420), (640, 660)], [(260, 285), (520, 532), (720, 750)]
dead = lambda f: any(a <= f < b for a, b in true + false) or f < 5
film = [dict(f=f, o=[], me=None, keys=[], mouse=None, dead=dead(f), score=None) for f in range(900)]
out, gone = M.happened(film, lambda f: picture(f, [5, *(b for _, b in true)], true))
print("taken out:", gone)
assert not set(gone) & {a for a, _ in true} and len(gone) >= 2 and all(not out[i]["dead"] for i in gone)
print("ok")
