"""Memory of moves that went badly in this game. Every 0.6 s of play is one try: what was held, where the player was, what came at it; and what followed: points, the end of
the run, or no answer at all. From that, answers of the model are changed while a run is played:
  an input that does nothing   is left out; where the pointer does nothing but the player is known, "point there" becomes the key that goes there
  a key that is clearly worse  than another one in this situation is swapped for that one
One answer in ten goes through unchanged, so that a wrong lesson can be unlearned. No game is known here; everything is forgotten with the game."""
import math
import random
import re
import threading
from collections import Counter, defaultdict, deque

from gga_agent import held

TRY, AFTER = 12, 24                      # frames of one try; frames in which its result shows
SURE, LEAST = 3.0, 5                     # standard errors that make "clearly"; tries before anything is said about a key
DEAF, QUIET, POINTER = 8, .3, 3         # presses before a key can be said to do nothing; how often things may seem to answer by themselves; tries of an unnamed pointer
PASS = .1
MOVES = ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "a", "d", "w", "s")


def situation(frame, size):
    """What is known about a moment, as separate small facts: where the player is, where from and what will soon hit it."""
    at = {o[0]: o for o in frame["o"]}
    me = at.get(frame["me"])
    if me is None:
        return ()
    out, soon = [("place x", min(4, max(0, int(5 * me[2] / size[0])))), ("place y", min(2, max(0, int(3 * me[3] / size[1]))))], None
    for o in frame["o"]:
        if o[0] == me[0] or o[4] * o[5] > .1 * size[0] * size[1]:
            continue
        dx, dy, vx, vy = o[2] - me[2], o[3] - me[3], o[6] - me[6], o[7] - me[7]
        v = vx * vx + vy * vy
        t = -(dx * vx + dy * vy) / v if v > .25 else -1
        if 0 < t < 30 and abs(dx + vx * t) < (o[4] + me[4]) * .6 and abs(dy + vy * t) < (o[5] + me[5]) * .6 and (soon is None or t < soon[0]):
            side = ("left" if dx < 0 else "right") if abs(dx) > abs(dy) else "above" if dy < 0 else "below"
            soon = t, side, o[1], ("left" if dx < 0 else "right") if abs(dx) <= abs(dy) else "above" if dy < 0 else "below"
    if soon:
        out += [("comes from", soon[1]), ("comes from, a bit", soon[1], soon[3]), ("what comes from", soon[2], soon[1])]
    return tuple(out)


def jobs(text, controls):
    """The keys the brief gives a job during play. What is only said of starting and restarting does not count. controls(text) -> keys."""
    return set(controls(". ".join(p for p in re.split(r"[.;!?\n]", text) if not re.search(r"(?i)\b(start|restart|again|begin|continue|retry|game over|title|menu)\b", p))))


def main_input(keys, mouse_moved):
    return keys[0] if len(keys) == 1 else "+".join(sorted(keys)) if keys else "mouse" if mouse_moved else "none"


class Memory:
    def __init__(self, keys, size, mouse, seed=0, named=()):
        self.named = set(named)                                                           # never said to do nothing: they may steer what is not seen, such as a speed
        self.keys, self.size, self.mouse, self.rng, self.lock = list(keys), size, mouse, random.Random(seed), threading.Lock()
        self.reads, self.frames, self.next = [], deque(maxlen=400), None                  # (frame, score, playing)
        self.open, self.tries = deque(), deque(maxlen=3000)                               # (frame, input, facts, answered); the same with its result
        self.sum = defaultdict(lambda: [0, 0.0, 0.0])                                     # (fact, input) -> tries, sum and sum of squares of the result
        self.said = defaultdict(lambda: [0, 0])                                           # input -> presses, presses that were answered; "idle" -> quiet moments
        self.speed, self.gains = defaultdict(list), deque(maxlen=200)
        self.pointed, self.bad, self.done = 0, deque(maxlen=40), Counter()

    # ---- what happened -----------------------------------------------------------------------------------------------
    def read(self, r):
        """The newest reading of the screen: (frame, score, whether a run is played)."""
        if r and (not self.reads or r[0] > self.reads[-1][0]):
            self.reads = (self.reads + [tuple(r[:3])])[-400:]

    def see(self, new):
        """Frames of the tracker's film, each once."""
        with self.lock:
            for d in new:
                self.frames.append(d)
                self._answered(len(self.frames) - 10)
                if self.next is None or d["f"] >= self.next:
                    self.next = d["f"] + TRY
                    self._try(d["f"])
            while self.open and self.reads and self.open[0][0] + TRY + AFTER <= self.reads[-1][0]:
                self._judge(*self.open.popleft())

    def _playing(self, a, b):
        near = [p for f, _, p in self.reads if a - TRY <= f <= b]
        return bool(near) and all(near)

    def _try(self, now):
        part = [d for d in list(self.frames)[-TRY - 1:] if d["f"] <= now]
        if len(part) <= TRY or part[-1]["f"] - part[0]["f"] > 2 * TRY:
            return
        held_most, n = Counter(tuple(sorted(d["keys"])) for d in part[1:] if d["keys"]).most_common(1)[0] if any(d["keys"] for d in part[1:]) else ((), 0)
        spots = {tuple(d["mouse"][:2]) for d in part if d.get("mouse")}
        what = main_input(list(held_most) if n >= 2 else [], len(spots) > 1)
        self.open.append((part[0]["f"], what, situation(part[0], self.size)))
        self.pointed += what == "mouse" and self._playing(part[0]["f"], now)
        ids = part[0]["me"]
        a, b = ({o[0]: o for o in d["o"]}.get(ids) for d in (part[0], part[-1]))
        if a and b and what in MOVES and held.alike(a, b):
            way, d = held.WAY[what], (b[2] - a[2], b[3] - a[3])
            if (v := (d[0] * way[0] + d[1] * way[1]) / max(1, n)) > .5:
                self.speed[what] = (self.speed[what] + [v])[-15:]

    def _answered(self, i):
        """Did a press that began at frame i change the way the player moves, or did something new appear beside it?"""
        if i < 10 or i + 9 >= len(self.frames):
            return
        d = self.frames[i]
        around = {k for j in range(i, i + 9) for k in self.frames[j]["keys"]}        # nothing else may be pressed or let go of meanwhile: that would answer too
        if any(self.frames[j]["keys"] for j in range(i - 4, i)) or not (len(d["keys"]) == 1 and around == set(d["keys"]) or not around and d["f"] % 10 == 0):
            return
        quiet = not d["keys"]
        if not self._playing(d["f"], d["f"] + 8):
            return
        near = [self.frames[j] for j in range(i - 10, i + 10)]
        at = [{o[0]: o for o in f["o"]} for f in near]
        me = at[10].get(d["me"])
        v = held.answer(at, near, 10, d["me"]) if me else None
        if v is None:
            return
        old = {q for a in at[:11] for q in a}
        born = any(q not in old and abs(o[2] - me[2]) < 2 * me[4] + o[4] and abs(o[3] - me[3]) < 2 * me[5] + o[5] for a in at[11:17] for q, o in a.items())
        s = self.said["idle" if quiet else d["keys"][0]]
        s[0], s[1] = s[0] + 1, s[1] + (math.hypot(*v) > held.LEAST or born)

    def _judge(self, f, what, facts):
        """-1 for a run that ends, else the points won, as a share of what a good try wins here."""
        before = [r for r in self.reads if f - 2 * TRY <= r[0] <= f]
        after = [r for r in self.reads if f < r[0] <= f + TRY + AFTER]
        if not before or not before[-1][2] or not after:
            return
        end = next((r for r in after if not r[2]), None)
        if end:
            result, why = -1.0, "the run ended"
        else:
            a, b = before[-1][1], after[-1][1]
            if a is None or b is None:
                return
            gain = max(0.0, float(b) - float(a)) / (after[-1][0] - before[-1][0])
            self.gains.append(gain)
            good = sorted(self.gains)[int(.9 * (len(self.gains) - 1))]
            result, why = (min(1.0, gain / good) if good > 0 else 0.0), None
        self.tries.append((f, what, facts, result))
        if why:
            self.bad.append((f, what, facts, why))
        for fact in (("always",), *facts):
            for u in (what, None):
                s = self.sum[fact, u]
                s[0], s[1], s[2] = s[0] + 1, s[1] + result, s[2] + result * result

    # ---- what follows from it ----------------------------------------------------------------------------------------
    def deaf(self, what):
        """Whether this input does nothing during play."""
        if what == "mouse":
            return not self.mouse and self.pointed >= POINTER
        if what in self.named:
            return False
        (n, yes), (m, by_itself) = self.said[what], self.said["idle"]
        if n < DEAF or m < 5 or by_itself / m > QUIET or yes / n > .1:
            return False
        t, rest = self.sum[("always",), what], self.sum[("always",), None]
        return t[0] >= LEAST and t[1] / t[0] <= (rest[1] - t[1]) / max(1, rest[0] - t[0]) + .05

    def better(self, what, facts):
        """The input that is clearly better than this one in a moment like this, or None: compared under each known fact by itself, and the clearest difference counts."""
        best = None
        for fact in (("always",), *facts):
            n, r, _ = self.sum[fact, what]
            total = self.sum[fact, None]
            if n < LEAST:
                continue
            spread = max(.05, total[2] / total[0] - (total[1] / total[0]) ** 2)
            for u in [*self.keys, "none"]:
                m, q, _ = self.sum[fact, u]
                if u == what or m < LEAST or u != "none" and (u not in MOVES or self.deaf(u)):
                    continue
                sure = (q / m - r / n) / math.sqrt(spread * (1 / n + 1 / m))
                if sure > SURE and (best is None or sure > best[1]):
                    best = u, sure
        return best and best[0]

    def towards(self, me, x, y):
        """(key, frames) that bring the player to a place, along the longer way; None when no key is known to go there."""
        dx, dy = x - me[2], y - me[3]
        for way, d in sorted((((1, 0), dx), ((0, 1), dy)), key=lambda a: -abs(a[1])):
            if abs(d) < max(me[4:6]) / 2:
                continue
            for k in self.keys:
                if held.WAY.get(k) == tuple(math.copysign(1, d) * w if w else 0 for w in way) and len(self.speed[k]) >= 3:
                    v = sorted(self.speed[k])[len(self.speed[k]) // 2]
                    return k, int(min(20, max(2, abs(d) / v)))
        return None

    def change(self, tool, params):
        """None to leave the model's answer as it is, else ("drop",), ("swap", old, new) or ("go", key, frames)."""
        with self.lock:
            if not self.frames or not self.reads or not self.reads[-1][2] or self.frames[-1]["f"] - self.reads[-1][0] > 60:
                return None
            pressed = [k for s in params.get("steps", []) for k in s.get("keys", [])] + ([params["key"]] if tool == "press_key" else [])
            point = next(((s["x"], s["y"]) for s in [params, *params.get("steps", [])] if s.get("x") is not None), None)
            what = pressed[0] if pressed else "mouse" if point else "none"
            if self.rng.random() < PASS:
                return None
            d = self.frames[-1]
            if self.deaf(what):
                me = {o[0]: o for o in d["o"]}.get(d["me"])
                go = self.towards(me, *point) if what == "mouse" and me else None
                new = None if go else self.better("none", situation(d, self.size))      # a wasted answer may as well be a good one
                self.done["pointer to key" if go else f"{what} to {new}" if new else f"left out {what}"] += 1
                return ("go", *go) if go else ("go", new, 8) if new else ("drop",)
            new = self.better(what, situation(d, self.size)) if what in MOVES or what == "none" else None
            if new:
                self.done[f"{what} to {new}"] += 1
                return "swap", what, new
            return None

    def notes(self):
        """What the model is told, in a few words."""
        with self.lock:
            out = [f"{'the mouse' if u == 'mouse' else u} does nothing during play" for u in dict.fromkeys(["mouse", "Space", *self.keys]) if self.deaf(u)]
            hits = Counter((w, next((v[1] for v in facts if v[0] == "comes from"), None)) for _, w, facts, _ in self.bad)
            for (w, side), n in hits.most_common(2):
                if n >= 3 and side:
                    out.append(f"{n} runs ended while {'nothing was pressed' if w == 'none' else w + ' was held'} and something came from {side}")
        return "; ".join(dict.fromkeys(out))[:300]

    def summary(self):
        with self.lock:
            return dict(tries=len(self.tries), before_an_end=sum(t[3] < 0 for t in self.tries), changed=dict(self.done), deaf=[u for u in dict.fromkeys(["mouse", "Space", *self.keys]) if self.deaf(u)], answered={k: tuple(v) for k, v in self.said.items()},
                        results={u: (n, round(r / n, 2)) for u in dict.fromkeys(["none", "mouse", "Space", *self.keys]) for n, r, _ in [self.sum[("always",), u]] if n},
                        bad=[(f, w, [" ".join(map(str, x)) for x in facts[2:3]], why) for f, w, facts, why in list(self.bad)[-10:]])
