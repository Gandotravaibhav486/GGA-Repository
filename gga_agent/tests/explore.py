"""The exploring phase, played against a made-up game of squares that is only seen as pictures: python gga_agent/tests/explore.py HOST_PROJECT"""
import os
import random
import sys
import time
from collections import Counter
from pathlib import Path

HOST = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[2])]
os.environ["PARLIAMENT_GOALS"] = "1"
import cv2                                                   # noqa: E402
import numpy as np                                           # noqa: E402
from gga_agent import aims, spot                             # noqa: E402
from gga_agent.colours import Colours                        # noqa: E402
from gga_agent.explore import Explorer, order                # noqa: E402

N, COLS, ROWS = 40, 20, 14
WAY = dict(ArrowLeft=(-1, 0), ArrowRight=(1, 0), ArrowUp=(0, -1), ArrowDown=(0, 1))


class Game:
    """Walls round and across, floor with a pattern, two coins that score, a thing that does nothing, a pit that ends the run; moves come 2 frames after a press. The film
    has no boxes but the player's, and that only once it was told who it is."""

    def __init__(self, answers=True, seed=2):
        self.rng, self.answers = random.Random(seed), answers
        self.me, self.score, self.dead, self.f, self.film, self.pics, self.todo = [5, 6], 0, 0, 0, [], {}, []
        self.walls = {(x, y) for x in range(COLS) for y in range(1, ROWS) if x in (0, COLS - 1) or y in (1, ROWS - 1) or x == 9 and y != 10}
        self.coins, self.pot, self.pit, self.known = {(7, 9), (3, 4)}, (3, 9), (14, 5), False
        self.moss = {(x, y) for x in range(COLS) for y in range(2, ROWS) if self.rng.random() < .3}
        self.said, self.touched = 0, []

    def picture(self):
        im = np.full((ROWS * N, COLS * N, 3), (40, 30, 10), np.uint8)
        box = lambda c, col, m: cv2.rectangle(im, (c[0] * N + m, c[1] * N + m), (c[0] * N + N - m - 1, c[1] * N + N - m - 1), col, -1)
        for c in self.moss:
            cv2.line(im, (c[0] * N + 8, c[1] * N + 30), (c[0] * N + 30, c[1] * N + 12), (60, 120, 40), 3)
        for c in self.walls:
            box(c, (150, 110, 70), 1)
            box(c, (90, 60, 30), 12)
        for c in self.coins:
            box(c, (0, 140, 255), 10)
        box(self.pot, (200, 200, 200), 7)
        box(self.pit, (30, 30, 220), 5)
        box(self.me, (60, 230, 250), 4)
        cv2.putText(im, f"Score {self.score}", (10, 28), 0, .8, (255, 255, 255), 2)
        return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()

    def frame(self, keys, new):
        if new and self.answers and new[0] in WAY:
            self.todo.append((self.f + 2, WAY[new[0]]))
        for at, (dx, dy) in [a for a in self.todo if a[0] == self.f]:
            c = self.me[0] + dx, self.me[1] + dy
            if c not in self.walls:
                self.me = list(c)
            if c in self.coins:
                self.coins.remove(c)
                self.score += 1
            self.touched += [n for n, at_ in (("pot", self.pot), ("pit", self.pit)) if c == at_]
        x, y = (self.me[0] + .5) * N, (self.me[1] + .5) * N
        self.pics[self.f] = self.picture()
        self.film.append(dict(f=self.f, o=[[1, "k1", x, y, 32.0, 32.0, 0.0, 0.0]] if self.known else [], me=1 if self.known else None, keys=keys, mouse=None,
                              score=self.score if self.f % 12 == 0 else None, dead=False))
        self.f += 1


def play(game, never=(), keep=False):
    e = Explorer(list(WAY) + ["r"], [COLS * N, ROWS * N], never)
    e.keep = keep
    for _ in range(20):
        game.frame([], [])
    return play_on(e, game, 1700)


def play_on(e, game, end):
    plan = []
    while game.f < end and not e.over:
        now = game.f - 1
        said = e.act(game.film[-600:], game.pics, now, now / 20, (now // 12 * 12, game.film[now // 12 * 12]["score"], True), {})
        if e.looking:                                        # its thread: in play frames go by meanwhile
            time.sleep(.02)
        if e.proof:
            game.known = True
        plan = [[d, k] for d, k in said] if said else plan
        for _ in range(4):
            keys = plan[0][1] if plan else []
            game.frame(keys, sorted(set(keys) - set(game.film[-1]["keys"])))
            if plan:
                plan[0][0] -= 1
                plan = plan[1:] if plan[0][0] <= 0 else plan
        if e.mark:
            game.film[-1]["touched"], e.mark = e.mark, None
        game.film[-1]["o"] += e.view(game.film[-1], game.pics[game.film[-1]["f"]])
    return e


assert "r" not in order([*WAY, "r"], ["r"]) and order(list(WAY))[:4] == ["ArrowLeft", "ArrowRight"] * 2
g = Game()
e = play(g, ["r"])
s = e.summary()
print({k: s[k] for k in ("over", "player", "step", "touched", "brought", "seconds")})
assert e.player == "by the keys" and all(abs(v - N) < .5 for v in e.step), s
assert all(np.allclose(e.effect[k], np.array(WAY[k]) * N, atol=.5) for k in WAY), e.effect
print("the player and its step are known from what the keys do, with no box to start from")
assert g.score == 2 and "pot" in g.touched, (g.score, g.touched, s)
print("it goes to the things and touches them, round the walls")
kinds, *_ = aims.goals(g.film, [{o[0]: o for o in f["o"]} for f in g.film])
gold = [k for k, v in e.found.items() if v["score"]]
assert len(gold) == 1 and kinds == gold, (kinds, e.found)
assert any(o[1] == gold[0] for f in g.film for o in f["o"])
print("what scored is a goal, what did nothing is not; and it is in the film")

g = Game()
e = play(g, ["r"], keep=True)
assert g.score == 2 and "pot" in g.touched
# told to the model: the picture, what was found, and its answer
from gga_agent import lesson                                 # noqa: E402
asked = []
def say(jpeg, text, tokens):
    asked.append((jpeg, text))
    return 'Well: {"things":{"A":"coin","Z":"x"},"go_for":["B","A","Q",3],"avoid":["B","C"],"strategy":"take the  coins"}'
L = lesson.Lesson(dict(description="Gather coins.", controls="Arrow keys", width=COLS * N, height=ROWS * N), say)
g.me = [4, 9]                                                # beside the pot, which it covered
g.frame([], [])
g.film[-1]["o"] += e.view(g.film[-1], g.pics[g.film[-1]["f"]])
assert L.due(e) and L.start(e, g.film, g.pics, {})
while L.busy:
    time.sleep(.01)
assert L.failed == 0 and L.notes() == "plan: take the coins", L.summary()
marks = {m["name"]: m for m in L.marks}
right = {"YOU": [tuple(g.me)], "pot": [g.pot], "pit": [g.pit]}
squares = {(round(a[0] / N - .5), round(a[1] / N - .5)) for m in L.marks for a in m["at"]}
assert squares <= {tuple(g.me), g.pot, g.pit} and g.pot in squares and tuple(g.me) in squares, L.marks
pot = next(m for m in L.marks if m["at"][0][0] // N == g.pot[0] and m["at"][0][1] // N == g.pot[1])
assert f"touching {pot['name']} brought no" in asked[0][1] and "was not touched yet" in asked[0][1] and "ArrowLeft moves YOU one step left" in asked[0][1] and "Gather coins." in asked[0][1], asked[0][1]
assert cv2.imdecode(np.frombuffer(asked[0][0], np.uint8), 1).shape == (ROWS * N, COLS * N, 3)
assert not (set(L.plan["avoid"]) & set(L.plan["go_for"])) and e.wanted == L.plan["go_for"] and not L.due(e)
for bad in ("no", '{"go_for":["A"]}', '{"strategy": " "}', "{broken"):
    try:
        L.read(bad, {"k1": "A"})
    except (ValueError, TypeError):
        continue
    raise AssertionError(bad)
L.say, L.knew = lambda *a: "nothing", None
for _ in range(5):
    L.start(e, g.film, g.pics, {})
    while L.busy:
        time.sleep(.01)
assert L.failed == 3 and L.notes() == "plan: take the coins"
L.failed, odd = 0, e.squares.odd
e.squares.odd = lambda: []                                    # one level fades into another
assert L.due(e) and not L.start(e, g.film, g.pics, {}) and not L.busy
e.asks = 999                                                  # and never rests: still no question about a picture with nothing marked
assert not L.start(e, g.film, g.pics, {}) and not L.busy
e.squares.odd, e.asks, L.failed = odd, 0, 3
print("the model is told once, with the right things marked, and a bad answer changes nothing")

# another turn
assert e.left()
g.coins |= {(12, 11), (5, 3)}
was, before = g.score, e.presses
assert g.touched[-1] != "pit"
e.wanted = [next(m["kind"] for m in L.marks if (m["at"][0][0] // N, m["at"][0][1] // N) == g.pit)]
e.again()
play_on(e, g, g.f + 700)
assert g.touched[-1] == "pit" or "pit" in g.touched, g.touched
print("what the model wants first is gone to first")
e.wanted, e.shunned = [], {k for k in e.done if not e.found[k]["score"]}
was, before = g.score, e.presses
e.again()
end = g.f + 700
play_on(e, g, end)
assert e.over and g.score == was + 2 and e.turns == 2 and e.presses > before, (g.score, was, e.summary())
print("another turn takes the new things, with what was known:", e.why)
for _ in range(2):
    e.again()
    play_on(e, g, g.f + 700)
if e.idle < 2:
    e.done_before = Counter()
print("turns that find nothing to do:", e.idle)

e = play(Game(answers=False), ["r"])
assert e.over and e.player is None and not e.proof and e.presses < 40, e.summary()
print("nobody answers the keys: nobody is taken for the player, and it ends:", e.why)
n = e.presses
assert e.left()
e.again()
g2 = Game(answers=False)
for _ in range(20):
    g2.frame([], [])
play_on(e, g2, 700)
assert e.over and n < e.presses <= n + 40 and e.left(), e.summary()
e.player = "by held keys"
assert not e.left()
print("another turn presses more where nobody answered, and none where the player is known")

e = Explorer(list(WAY), [800, 560])
assert e.act([], {}, 5, .2, None, {}) is None and e.act(g.film[:60], g.pics, 59, 3, (48, 0, False), {}) is None and not e.over
assert e.act(g.film[:60], {}, 59, 91, (48, 0, True), {}) is None and e.over
e = Explorer(list(WAY), [800, 560])
assert e.act([None] * 20, {}, 59, 3, (48, 0, True), {}) is None and e.why.startswith("error")
print("not in a menu, not for ever, and an error ends only the exploring")

c, im = Colours(), cv2.imdecode(np.frombuffer(g.pics[0], np.uint8), 1)
right, wrong = (5.5 * N, 6.5 * N, 32, 32), (3.5 * N, 9.5 * N, 26, 26)
c.learn(im, *right, proof=True)
for _ in range(3):
    c.learn(im, *wrong)
x, y, *_ = c.find(im)
assert abs(x - right[0]) < 8 and abs(y - right[1]) < 8, (x, y)
c.learn(im, *wrong)
x, y, *_ = c.find(im)
assert abs(x - wrong[0]) < 8 and abs(y - wrong[1]) < 8, (x, y)
e = Explorer(list(WAY), [800, 560])
for f, score in [(f, 3 if f >= 144 else 1) for f in range(0, 160, 12)]:            # food at 40, the exit at 130, which pays
    e.pending += [(k, n, None) for k, n in (("food", 40), ("exit", 130)) if f - 12 < n <= f]
    e._points((f, score, True), f)
e._points((200, 3, True), 200)
assert e.later == {"food": 1} and e.found["food"]["nothing"] == 1 and e.found["exit"]["score"] == 1, (e.later, e.found)
e.pending = [("pot", 210, None)]
e._points((240, 3, True), 240)
e.died()
e._points((300, 5, True), 300)
assert e.later["pot"] == 0
frames = [dict(f=f, o=[], me=None, keys=[], score={0: 1, 60: 1, 132: 1, 150: 3, 200: 3}.get(f), dead=False, **({"touched": "food"} if f == 40 else {})) for f in range(260)]
assert aims.goals(frames, [{} for _ in frames])[2] == {"food": {"later": 1}}
frames[100]["dead"] = True
assert aims.goals(frames, [{} for _ in frames])[2] == {"food": {"nothing": 1}}
print("what pays later in the same run is not held worthless, and not across the end of a run")

for size in (37.0, 40.0, 43.0):                              # measured up to 3 px of the small picture off
    q = spot.Squares([size, size], (5.5 * N + 2, 6.5 * N - 2), g.pics[0], COLS * N)
    assert q.good and abs(q.step[0] - N) < .4, (size, q.step)
print("the squares are found from a step measured roughly")

c, im = Colours(), cv2.imdecode(np.frombuffer(g.pics[0], np.uint8), 1)
print("the proof outweighs three answers of the model, not four")
print("ok")
