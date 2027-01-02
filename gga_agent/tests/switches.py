"""Every setting of the switches does its own thing and nothing else, no model: python gga_agent/tests/switches.py HOST_PROJECT"""
import itertools
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOST = Path(sys.argv[1]).resolve()
NAMES = "PARLIAMENT_PLAYER", "PARLIAMENT_FAST", "PARLIAMENT_RELAX", "PARLIAMENT_METER", "PARLIAMENT_REAL_ENDS", "PARLIAMENT_REST", "PARLIAMENT_AHEAD", "PARLIAMENT_MEASURE", "PARLIAMENT_COLOUR", "PARLIAMENT_STEER", \
    "PARLIAMENT_TAPS", "PARLIAMENT_GOALS", "PARLIAMENT_EXPLORE", "PARLIAMENT_BADMOVES", "PARLIAMENT_LESSON", "PARLIAMENT_AGAIN", "PARLIAMENT_COACH", "PARLIAMENT_LABELS"
ONE = '''
import json, sys
from types import SimpleNamespace
from agents import live
from agents import mind as host_mind
host_watch, host_planner, host_referee = live.Watch, live.Planner, host_mind.Referee
from gga_agent import agent, parliament as P
from gga_agent.player import AskingWatch
import gga_agent.mind
at = lambda i, moving: dict(o=[[1, "k1", 5.0 * i * moving, 0, 9, 9, 0, 0]], me=1)
film = lambda moving: [at(i, moving) for i in range(100)]
MOUSE, KEYS = dict(controls="Left-click a block to dig it."), dict(controls="Use the arrow keys to move.")
seen = lambda f, info: P.V.has_player(P.steered(f, info))
live.Agent._summary = lambda self: {}
a = object.__new__(agent.Agent)
a.watch = SimpleNamespace(count={}, p=SimpleNamespace(own=agent.OWN))
assert live.Watch in (host_watch, AskingWatch)
asked = []
def writer(through, *_, tune_s=20, **more):
    text = [{"role": "user", "content": P.brief.EVENTS}]
    asked.extend([tune_s, through(text, 1, 1, 0, True)])
    return dict(code=None, log=[], score=None, cv=None, chosen=None, trusted=False, why="", seconds=0, first_s=None, first_trusted_s=None)
Real = P.Parliament
P.host_write, P.Parliament = writer, lambda *a: SimpleNamespace(calls=0, rules={})
P.write(lambda *a: ["reply"], MOUSE, film(0), {}, b"")
# a film in which the player runs, a rock rests and a rare thing drifts
from sim import validator as V
see = lambda i: dict(o=[[1, "k1", 50.0 + 3 * i, 9.0, 9.0, 9.0, 3.0, 0.0]] + [[q, "k3", 20.0 + 2.0 * i + q, 90.0, 9.0, 9.0, 2.0, 0.0] for q in ((2,) if i < 14 else ())], me=1, keys=[], mouse=None)
F = [see(i) for i in range(200)]
P.brief.prompt = lambda *a, **k: "\\nGAME: x"
p = Real(None, dict(width=900, height=200), F, [], b"")
p.refit()
k3 = [round((V.simulate(p.program(), F, [6], [900, 200])["ends"][0]["2"][0] - F[6]["o"][1][2]) / 40, 1)]
# a player that goes at full speed at once while a key is held, and else glides to a stop
x, v, G = 50.0, 0.0, []
for i in range(300):
    keys = [["d"], [], ["a"], [], []][i // 12 % 5]
    G.append(dict(o=[[1, "k1", x, 9.0, 9.0, 9.0, v, 0.0]], me=1, keys=keys, mouse=None))
    v = 6.0 if "d" in keys else -6.0 if "a" in keys else .8 * v
    x += v
q = Real(None, dict(width=900, height=200), G, [], b"")
steers = any("(0.0 if" in s for s in map(str, q.measured.get("player", [])))
from gga_agent.player import Player
# a player that goes a square per press, onto things that score
x, H, n = 20.0, [], 0
for i in range(600):
    H.append(dict(o=[[1, "k1", x, 9.0, 9.0, 9.0, 0.0, 0.0]] + [[5, "k5", 200.0, 9.0, 9.0, 9.0, 0.0, 0.0]] * (abs(x - 200) < 100), me=1, keys=["d"] if i % 12 < 2 else [], mouse=None, score=n))
    x = 20.0 if x > 230 else x + 20 if i % 12 == 1 else x
    n += i % 12 == 1 and x == 200
h = Real(None, dict(width=900, height=200), H, [], b"")
h.refit()
code = h.program()
aims = [h.taps is not None, h.tapping, h.goals == ["k5"], "TAPS" in code, "GOALS" in code]
started = []
live.Agent._new_game = lambda self, obs: self.__dict__.update(keys=["ArrowLeft", "ArrowRight"], size=[90, 90], ways=[], tests=[1], mouse=False, base=SimpleNamespace())
b = object.__new__(agent.Agent)
b._new_game(SimpleNamespace(info=dict(controls="arrow keys")))
assert (b.tests == []) == (b.explorer is not None)
explores = b.explorer is not None
stuck = SimpleNamespace(over=True, spent=0, left=lambda: True)
b.explorer, b.in_charge, b.mind = stuck, "baseline", SimpleNamespace(state=dict(may=False, last=None))
from collections import deque
def stood(t, score, planner=0):
    b.drove = deque((t - i / 5, i < planner) for i in range(450))
    b.mind.state.update(last=(int(20 * t), score, True))
    return b._stuck(SimpleNamespace(elapsed_s=t, info=dict(remaining_s=600 - t)))
assert not any(stood(t, None) for t in range(0, 200, 5))                                         # a score nobody reads says nothing
assert not any(stood(t, t) for t in range(200, 300)) and not stood(301, 999) and not any(stood(t, 299) for t in range(302, 380))       # it rises; one wrong reading is no best
assert not stood(395, 5, planner=100) and stood(396, 5, planner=5)                                                # never while a program plays; one that had 1% of the moves is not playing
b.in_charge = "planner"
assert not stood(397, 5)
b.in_charge, stuck.spent = "baseline", 151 * 20
assert not stood(398, 5)                                                                         # a quarter of the game at most
print(json.dumps(dict(labels=type(b.base).__name__ == "Told" and b.labels is not None, coaches=b.coach is not None, teaches=b.lesson is not None, remembers=b.moves is not None, explores=explores, steers=steers, colours=Player(90, 90).colours is not None, asks=issubclass(live.Watch, AskingWatch), still_mouse=seen(film(0), MOUSE), others=seen(film(1), MOUSE) and seen(film(0), KEYS) and seen(film(1), KEYS),
                      tune_s=asked[0], waits=asked[1] == ["reply"], noted=P.NOTES[-1]["player_check"], meter=live.Planner is not host_planner, referee=host_mind.Referee is not host_referee,
                      aims=aims, moves=[k3[0] == 1, bool(p.missed), bool(p.measured)], state=a._summary()["switches"])))
'''


def run(setting):
    env = {k: v for k, v in os.environ.items() if k not in NAMES} | {k: v for k, v in zip(NAMES, setting) if v is not None}
    env["PYTHONPATH"] = os.pathsep.join(map(str, (HOST, HOST / "agents", HOST / "data/gga_official", Path(__file__).resolve().parents[2])))
    p = subprocess.run([sys.executable, "-c", ONE], env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr[-1500:]
    return json.loads(p.stdout.splitlines()[-1])


settings = [s if s[0] is None else (s + ("0",) * len(NAMES))[:len(NAMES)] for s in [s + ("0",) * (len(NAMES) - len(s)) if s[0] else s for s in [s + ("0",) for s in [a + ("0",) * 10 for a in itertools.product("01", repeat=3)] + [("1", "1", "0") + b + ("0",) * 8 for b in itertools.product("01", repeat=2)] + \
    [("1", "1", "0", "1", "1") + b + ("0",) * 5 for b in itertools.product("01", repeat=3)] + [("1", "1", "0") + ("1",) * 5 + b + ("0",) * 3 for b in itertools.product("01", repeat=2)] + \
    [("1", "1", "0") + ("1",) * 7 + b + ("0",) for b in itertools.product("01", repeat=2)] + [("1", "1", "0") + ("1",) * 8 + ("0", "1")]] + [("1", "1", "0") + ("1",) * 8 + ("0", "0", "1"), (None,) * len(NAMES)] + [("1", "1", "0") + ("1",) * 8 + ("0", "1", "0") + b for b in itertools.product("01", repeat=2)]] + \
    [("1", "1", "0") + ("1",) * 8 + ("0", a, "0", b, "0", "1") for a, b in (("0", "0"), ("1", "0"), ("1", "1"))]]
KEYS = "player", "fast", "relax", "meter", "real_ends", "rest", "ahead", "measure", "colour", "steer", "taps", "goals", "explore", "badmoves", "lesson", "again", "coach", "labels"
with ThreadPoolExecutor(4) as ex:
    for s, got in zip(settings, ex.map(run, settings)):
        on = {k: k not in ("relax", "goals", "explore", "badmoves", "lesson", "again", "coach", "labels") if v is None else v == "1" for k, v in zip(KEYS, s)}       # unset: everything but the relaxed check, the goals, the exploring and the memory of bad moves
        want = dict(labels=on["labels"] and on["player"], coaches=on["coach"], asks=on["player"], still_mouse=not on["relax"], others=True, tune_s=8 if on["fast"] else 20, waits=not on["fast"], noted=not on["relax"], meter=on["meter"],
                    referee=on["meter"] or on["real_ends"], moves=[on["rest"], on["ahead"], on["measure"]], colours=on["colour"], steers=on["measure"] and on["steer"], aims=[on["taps"]] * 2 + [on["goals"], on["taps"], on["goals"]], teaches=on["lesson"] and on["explore"], explores=on["explore"], remembers=on["badmoves"], state=dict(on, labels_catch=on["labels"]))
        assert got == want, (s, got, want)
        print(*(k for k in KEYS if on[k]), "ok")
