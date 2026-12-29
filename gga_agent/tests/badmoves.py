"""The memory of bad moves on made-up games where the right answer is known: python gga_agent/tests/badmoves.py HOST_PROJECT"""
import random
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
from gga_agent.badmoves import Memory, jobs                          # noqa: E402

SIZE = (600, 600)


def play(game, seconds, seed=1, keys=("ArrowLeft", "ArrowRight"), said=("ArrowLeft", "ArrowRight", "Space", "mouse", "none"), mouse=False, use=True):
    """A player that answers at random, 0.4 s each, through the memory. game: "rain", "shoot", or "chance", where points and ends have nothing to do with the keys."""
    rng, m = random.Random(seed), Memory(keys, SIZE, mouse, seed)
    x, rain, shots, score, runs, now, until, held_now, at, n, dead = 300.0, [], [], 0.0, 0, 0, 0, [], [300, 300], 100, 0
    log = dict(ends=0, changed=0, right=0)
    for f in range(int(seconds * 20)):
        if f % 8 == 0:
            what = rng.choice(said)
            act = ("move", dict(x=rng.randrange(600), y=300)) if what == "mouse" else ("sequence", dict(steps=[dict(keys=[] if what == "none" else [what])]))
            new = m.change(*act) if use else None
            held_now, until = [] if what in ("mouse", "none") else [what], f + 8
            if what == "mouse":
                at = [act[1]["x"], 300]
            if new:
                log["changed"] += 1
                held_now = [] if new[0] == "drop" or new[-1] == "none" else [new[1] if new[0] == "go" else new[2]]
                until = f + (new[2] if new[0] == "go" else 8)
        keys_now = held_now if f < until else []
        v = 6.0 * (("ArrowRight" in keys_now) - ("ArrowLeft" in keys_now))
        x = min(585.0, max(15.0, x + v))
        if f % 24 == 0:
            n += 1
            rain.append([n, x + rng.uniform(-60, 60), 0.0])
        if game == "shoot" and "Space" in keys_now and f % 8 == 0:
            n += 1
            shots.append([n, x, 520.0])
        for r in rain:
            r[2] += 10
        for s in shots:
            s[2] -= 20
        if dead:
            dead -= 1
        elif game == "rain" and any(abs(r[1] - x) < 30 and abs(r[2] - 550) < 30 for r in rain) or game == "chance" and rng.random() < .01:
            log["ends"], dead = log["ends"] + 1, 20
        if game == "shoot":
            for s in shots[:]:
                if (r := next((r for r in rain if abs(r[1] - s[1]) < 25 and abs(r[2] - s[2]) < 25), None)):
                    score, _, _ = score + 1, rain.remove(r), shots.remove(s)
        elif game == "chance":
            score += rng.random() < .05
        else:
            score += .05
        rain, shots = [r for r in rain if r[2] < 600], [s for s in shots if s[2] > 0]
        o = [[1, "me", x, 550.0, 30.0, 30.0, v, 0.0]] + [[r[0], "rain", r[1], r[2], 30.0, 30.0, 0.0, 10.0] for r in rain] + [[s[0], "shot", s[1], s[2], 6.0, 12.0, 0.0, -20.0] for s in shots]
        if f % 12 == 0:
            m.read((f, int(score), not dead))
        m.see([dict(f=f, o=o, me=1, keys=list(keys_now), mouse=[*at, False])])
    return m, dict(log, score=score)


m, _ = play("rain", 300)
assert set(m.summary()["deaf"]) == {"mouse", "Space"}, m.summary()
print("useless inputs found:", m.summary()["deaf"], "| told to the model:", m.notes())
m, _ = play("shoot", 300, keys=("ArrowLeft", "ArrowRight", "Space"))
assert "Space" not in m.summary()["deaf"], m.summary()
m, _ = play("rain", 300, mouse=True)
assert "mouse" not in m.summary()["deaf"]                     # the brief names it
print("a key that shoots and a pointer the brief names are kept")
sys.path[:0] = [sys.argv[1], sys.argv[1] + "/data/gga_official"]
from sim.planner import controls                               # noqa: E402
named = lambda text: controls("", text)[0]
START = "Press Space to start and again after a game over. "
for text, want in ((START + "Left and Right arrows change lane, Up accelerates, Down brakes.", {"ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"}), (START + "Up arrow or Space jumps.", {"ArrowUp", "Space"}),
                   ("Press Space to start, and again after dying; use the arrow keys to steer.", {"ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"})):
    assert want <= jobs(text, named) and ("Space" in want) == ("Space" in jobs(text, named)), (text, jobs(text, named))
m, _ = play("rain", 300)
m.named = {"Space"}
assert m.summary()["deaf"] == ["mouse"]
print("keys with a job in the brief are never left out")
swaps = sum(v for s in range(12) for k, v in play("chance", 300, s)[0].done.items() if " to Arrow" in k and "pointer" not in k or k.endswith("to none"))
asked = 12 * 300 * 2.5 * .6
print(f"nothing to learn: {swaps} of {asked:.0f} answers swapped")
assert swaps < .05 * asked
off, on = (sum(play("rain", 600, s, use=u)[1]["ends"] for s in range(6)) for u in (False, True))
print(f"dodging: {off} runs ended without the memory, {on} with it")
assert on < off
print("ok")
