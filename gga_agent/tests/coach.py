"""The coach: when it asks, what it keeps, and that it stays out of the exploring. No model: python gga_agent/tests/coach.py HOST_PROJECT"""
import os
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace as NS

os.environ.update(PARLIAMENT_COACH="1", PARLIAMENT_EXPLORE="1")
HOST = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[2])]
from gga_agent import agent                                # noqa: E402
from gga_agent.coach import Coach                          # noqa: E402

INFO = dict(description="Eat dots.", controls="Arrow keys.", remaining_s=500)
REPLY = '```json\n{"learned":"dots bring points","strategy":"go to the dots %d"}\n```'


def see(t):
    return NS(elapsed_s=t, image=b"picture %d" % t, info=INFO)


def run(c, times, exploring=lambda t: False, planner=lambda t: False, score=lambda t: int(t), playing=lambda t: True):
    for t in times:
        c.step(see(t), (int(20 * t), score(t), playing(t)), exploring(t), planner(t), ["t=1 left"])
        while c.busy:
            time.sleep(.001)


asked = []
say = lambda pictures, text, tokens: (asked.append((pictures, text)), REPLY % len(asked))[1]
half = lambda a, b: [a + i / 2 for i in range(int(2 * (b - a)))]

c = Coach(say)
run(c, half(0, 100))
s = c.summary()
assert [p["t"] for p in s["plans"]] == [8, 28, 48, 68, 88] and [p["score"] for p in s["plans"]] == [8, 28, 48, 68, 88] and [p["score_after"] for p in s["plans"]] == [28, 48, 68, 88, 99], s
assert asked[2][0][-1] == b"picture 48" and len(asked[2][0]) == 3 and "go to the dots 2" in asked[2][1] and "at score 28" in asked[2][1] and "dots bring points" in asked[2][1], asked[2]
assert c.notes() == "dots bring points; plan: go to the dots 5"
print("asks after 8 s and then every 20 s, knows its last strategy and the scores")

# exploring at 0-30 and again at 60-75: nothing asked, nothing told
asked.clear()
c, on, told = Coach(say), lambda t: t < 30 or 60 <= t < 75, []
for t in half(0, 110):
    run(c, [t], exploring=on)
    told.append((t, c.notes()))
at = [p["t"] for p in c.summary()["plans"]]
assert at == [38, 58, 83, 103] and all(not on(t) for t in at) and all(not n for t, n in told if on(t)) and [n for t, n in told if t == 75] == ["dots bring points; plan: go to the dots 2"], (at, told)
print("nothing is asked or told while exploring; asked at", at)

# a question on its way when the exploring begins: its answer is not used
gate = threading.Event()
c = Coach(lambda *a: (gate.wait(5), REPLY % 1)[1])
c.step(see(0), (0, 1, True), False, False, [])
c.step(see(9), (180, 1, True), False, False, [])
assert c.busy
c.step(see(10), (200, 1, True), True, False, [])
gate.set()
while c.busy:
    time.sleep(.001)
c.step(see(11), (220, 1, True), False, False, [])
assert c.dropped == 1 and not c.plans and not c.notes()
print("an answer that comes in the middle of exploring is thrown away")

c = Coach(say)
run(c, half(0, 60), planner=lambda t: True)
assert not c.asked
c = Coach(say)
run(c, half(0, 60), playing=lambda t: False)
assert not c.asked
c = Coach(say)
run(c, half(0, 60), playing=lambda t: int(t) % 20 != 15, score=lambda t: None)
assert c.ends == 3 and c.plans[-1]["score"] is None and c.summary()["plans"][0]["ended"] == 1, (c.ends, c.summary())
for bad in ("no", "{}", '{"strategy":""}', '{"strategy":3}', "[1]"):
    c = Coach(lambda *a: bad)
    run(c, half(0, 300))
    assert c.failed == c.asked == 5 and not c.notes(), (bad, c.summary())
print("silent while the planner plays and in menus; gives up after five bad answers")

# in the agent: the moves of the exploring go out untouched, and the prompt has no word of the coach until it is over
a = object.__new__(agent.Agent)
moves = []
agent.live.Agent.step = lambda self, obs, tools: moves.append(("explore", obs.elapsed_s)) or moves[-1]
agent.live.Agent._new_game = lambda self, obs: self.__dict__.update(keys=["ArrowLeft", "ArrowRight"], size=[90, 90], ways=[], tests=[], mouse=False)
a.base, a.mind, a.in_charge = agent.Told(), NS(state=dict(last=(0, 1, True))), "baseline"
a._new_game(NS(info=dict(INFO, width=90, height=90)))
a.coach.say = say
asked.clear()
for t in half(0, 60):
    a.mind.state["last"] = (int(20 * t), 1, True)
    a.explorer.over = t >= 30
    assert a.step(see(t), None) is moves[-1]
    if t < 30:
        assert not asked and a.base.notes() == ""
    while a.coach.busy:
        time.sleep(.001)
assert len(asked) == 2 and "plan: " in a.base.notes() and not a.coach.why, (len(asked), a.coach.why)
a.explorer.over = False                                    # exploring again: from that very moment, before the coach's next step
assert a.base.notes() == ""
a.coach.step = lambda *x: 1 / 0                            # a broken coach costs no move
assert a.step(see(61), None) is moves[-1] and "ZeroDivision" in a.coach.why
print("in the agent: no word while exploring, its moves untouched, and a broken coach costs none")
print("ok")
