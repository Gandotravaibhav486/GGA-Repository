"""The first seconds of a game, spent on finding out: what each key does, and what comes of touching things. Knows no game.

First every key alone, with a pause after it, opposite keys in turn so that a wall stops only one of them; if a press is no step of its own, each key is also held.
Where presses are steps, the picture is cut into squares, and squares that look like few others are things too: the tracker misses much of what lies on a patterned floor.
Then, in a game of steps, the player goes to one thing of each kind and touches it, nothing else being pressed, so that points that follow can only come from that. What the vision
model called dangerous comes last and once: it is wrong about that at times, a lost run costs only time, and what ends a run is worth knowing. Every touch is written into the film; gga_agent/aims.py reads it there.

PoE-World's planner looks for contacts too, but inside a learned program; here there is none yet, only how far each key was just seen to move the player."""
import heapq
import math
import threading
from collections import Counter, deque

from gga_agent import aims, spot

FPS = 20
TAP, REST, HOLD, SETTLE = 2, 9, 12, 8              # frames a key is tapped, left alone after it, held, left alone after that
ROUNDS, FOR_S, UNTIL_S, EACH_S = 4, 45, 90, 14     # taps per key; seconds of play it may take; game time after which it is over; seconds for one thing
FRESH, SEEN, WAIT_S = 3 * FPS, 24, 4               # age of a reading that still counts; frames after a touch in which points are its doing; seconds to wait for a player to be known
MOVED, MANY, BIG, TOUCHES, AGAIN = 4, 14, 4, 2, 4  # px that count as moving; more of a kind are floor or letters; player's sizes; touches per kind, and of one that scored
SKIP = {"text", "scenery", "platform", "cursor", "projectile", "player"}
DANGER = {"enemy", "hazard"}
PAIRS = (("ArrowLeft", "ArrowRight"), ("ArrowUp", "ArrowDown"), ("a", "d"), ("w", "s"))
GOOD = {"pickup", "goal", "piece"}


def order(keys, never=()):
    """The keys to tap, in turn: pairs back and forth, arrows before letters, all else after; those that start, stop or restart a game are left out."""
    keys, out = [k for k in keys if k not in never and k not in ("Enter", "Escape", "Tab")], []
    pairs = [p for p in PAIRS if p[0] in keys and p[1] in keys]
    if len(pairs) > 2:
        pairs = pairs[:2]                          # the same twice
    for _ in range(ROUNDS // 2):
        for p in pairs:
            out += [*p, *p]
    paired = {k for p in PAIRS for k in p}
    return out + [k for k in keys if k not in paired or not pairs] * 2


class Explorer:
    def __init__(self, keys, size, never=()):
        self.size, self.todo, self.held = size, deque(order(keys, never)), False
        self.keys = list(dict.fromkeys(self.todo))
        self.began, self.over, self.until, self.last = None, not self.todo, 0, None
        self.went, self.effect, self.step = {k: [] for k in self.keys}, {}, None      # what presses did; px per press or per frame held; the square, if presses are steps
        self.blocked, self.aim, self.aim_till, self.stuck = set(), None, 0, 0
        self.done, self.given_up, self.pending, self.found, self.mark = Counter(), Counter(), [], {}, None
        self.scores, self.shots, self.finds, self.looking, self.proof, self.player = {}, [], [], 0, None, None     # pictures before each tap; what answered the keys in them; proof: for the tracker
        self.squares, self.into, self.scene = None, None, None                       # the picture in squares, when the steps are known both ways; the look of the square a press led to
        self.why, self.presses, self.waited, self.played = "", 0, 0, 0

    # ---- called at every decision --------------------------------------------------------------------------------------
    def act(self, *a):
        """[[frames, keys]] to press now, [] while waiting, or None when it is not its turn. An error ends the exploring, not the game."""
        try:
            return self._act(*a)
        except Exception as exc:
            at = exc.__traceback__
            while at.tb_next:
                at = at.tb_next
            return self._end(f"error: {type(exc).__name__}: {exc}"[:120] + f" (line {at.tb_lineno})")

    def _act(self, film, pics, now, elapsed, reading, roles):
        if self.over:
            return None
        if elapsed > UNTIL_S or self.played > FOR_S * FPS:
            return self._end("time")
        if not reading or not reading[2] or now - reading[0] > FRESH or len(film) < 10:
            self.last, self.aim, self.shots = None, None, []
            return None                                            # a menu, or nobody knows: the baseline's business
        self.played += min(20, max(0, now - (self.began or now)))
        self.began = now
        self._points(reading, now)
        if now < self.until or film[-1]["f"] < self.until - 6:     # the tracker may lag behind
            return [] if now < self.until + FPS else self._next(film, pics, now, roles)
        return self._next(film, pics, now, roles)

    def _next(self, film, pics, now, roles):
        self._learn(film)
        if self.step is None:
            self._look(film, pics)
        if self.todo and self.step is None:
            key = self.todo.popleft()
            self.shots = self.shots[-4:] + [(key, pics.get(film[-1]["f"]))] if not self.held else []
            return self._press(film, now, key, HOLD if self.held else TAP, SETTLE if self.held else REST)
        if self.looking:
            self.until = now + 2
            return []
        if not self.held:
            self._steps(film)
            if self.step is None:
                self.held = True
                self.todo.extend(self.keys)
                return self._next(film, pics, now, roles)
        if self.step is None:                                      # who the player is was not proven, and holding keys is too rough to go anywhere by
            return self._end("a press is no step")
        me = self._me(film)
        if me is None:
            self.waited += 1
            if self.waited * 4 > WAIT_S * FPS:
                return self._end("no player known")
            self.until = now + 4
            return []
        self.waited = 0
        if self.squares and not self.squares.at:                   # filled by the tracker's thread: view()
            self.until = now + 1
            return []
        return self._touch(film, now, me, roles)

    def _end(self, why):
        self.over, self.why, self.aim = True, why, None
        return None

    def _press(self, film, now, key, frames, rest):
        me = self._me(film)
        self.last = (key, frames, film[-1]["f"], me[0], me[2], me[3]) if me else None
        self.until, self.presses = now + frames + rest, self.presses + 1
        return [[frames, [key]], [rest, []]]

    @staticmethod
    def _me(film):
        d = film[-1]
        return next((o for o in d["o"] if o[0] == d["me"]), None) if d["me"] is not None else None

    # ---- who answers them ----------------------------------------------------------------------------------------------
    def _look(self, film, pics):
        """After four taps of a pair in turn: what came and went with them in the pictures. Believed when two such rounds agree; then the steps are known, and the player."""
        s = self.shots
        if len(s) >= 4 and not self.held and (pair := (s[-4][0], s[-3][0])) in PAIRS and pair == (s[-2][0], s[-1][0]):
            shots, self.shots = [p for _, p in s[-4:]] + [pics.get(film[-1]["f"])], s[-1:] if self.todo else []
            if None not in shots:
                self.looking += 1

                def job():
                    try:
                        axis = PAIRS.index(pair) % 2
                        got = spot.answers(shots, axis)
                        if got:
                            self.finds.append((pair, axis, *got, shots))
                    finally:
                        self.looking -= 1
                threading.Thread(target=job, daemon=True).start()
        for i, a in enumerate(self.finds):
            for b in self.finds[:i]:
                if self._agree(a, b):
                    return self._known(a, b)

    @staticmethod
    def _agree(a, b):
        """Two finds of the same thing: as big, no further apart than a step, and with the same step if the keys were the same."""
        (p, _, (x, y, w, h), s, *_), (q, _, (x2, y2, w2, h2), t, *_) = a, b
        m, n = (max(abs(v) for d in e.values() for v in d) for e in (s, t))
        return .6 < w / w2 < 1.67 and .6 < h / h2 < 1.67 and abs(x - x2) <= 1.3 * max(m, n) and abs(y - y2) <= 1.3 * max(m, n) and (p != q or abs(m - n) <= .15 * max(m, n))

    def _known(self, a, b):
        square, pairs = [1e9, 1e9], {}
        for pair, axis, _, step, *_ in (a, b):
            (which, d), = step.items()
            square[axis] = abs(d[axis])
            for i, k in enumerate(pair):
                pairs[k] = tuple(v * (1 if i == which else -1) for v in d)
        self.effect, self.step, self.held = pairs, square, True
        self.todo = deque(k for k in self.todo if k not in pairs and k in self.went and not any(k in p for p in PAIRS))
        self.player = "by the keys"
        if max(square) < 1e9:
            shots, box = max((a, b), key=lambda f: f[4])[5], max((a, b), key=lambda f: f[4])[2]
            still = 0 if 0 in max((a, b), key=lambda f: f[4])[3] else 1
            self.looking += 1

            def job():                                             # takes about a second
                try:
                    found = spot.Squares(square, box[:2], shots[still], self.size[0])
                    if found.good:
                        self.step = found.step
                        self.effect = {k: tuple(math.copysign(found.step[i], v[i]) if abs(v[i]) > 1 else 0.0 for i in (0, 1)) for k, v in pairs.items()}
                        self.squares = found
                finally:
                    self.looking -= 1
            threading.Thread(target=job, daemon=True).start()
        self.proof = [(f[4 + 1][0 if 0 in f[3] else 1], f[2]) for f in (a, b)]       # a picture with the player at rest, and its box

    # ---- what the keys do ----------------------------------------------------------------------------------------------
    def _learn(self, film):
        """How far the last press took the player."""
        if not self.last:
            return
        key, frames, f, who, x, y = self.last
        self.last, me = None, self._me(film)
        if me is None or me[0] != who and not self.squares:
            return
        dx, dy = me[2] - x, me[3] - y
        scene, self.scene = self.scene, None
        if self.squares and self.aim and (math.hypot(dx / self.step[0], dy / self.step[1]) > 2.5 or scene not in (None, self.squares.scene)):      # carried off, or all is new: by what it stepped on?
            c, a = self._cell(x, y), self.aim[0]
            if abs(self.effect[key][0] + self.squares.middle(c)[0] - a[2]) < 5 and abs(self.effect[key][1] + self.squares.middle(c)[1] - a[3]) < 5:
                self._touched(a[1], film[-1]["f"])
            self.into, self.blocked = None, set()
            return
        self.went[key].append((dx, dy, frames))
        into, self.into = self.into, None
        if into is not None and self.step and key in self.effect:
            went = max(abs(dx), abs(dy)) >= .6 * max(map(abs, self.effect[key]))
            if went and into not in self.squares.few:              # a thing it stepped on is no floor
                self.squares.free.add(into)
            elif not went and into not in self.squares.free:
                self.squares.wall.add(into)
        if self.step and key in self.effect and max(abs(dx), abs(dy)) < .3 * max(map(abs, self.effect[key])):
            self.blocked.add((self._cell(x, y), key))
            self.stuck += 1
        elif max(abs(dx), abs(dy)) >= MOVED:
            self.stuck = 0
        else:
            self.stuck += 1

    def _steps(self, film):
        found = aims.taps(film, [{o[0]: o for o in d["o"]} for d in film])
        if not found:
            return
        for a, b in PAIRS:                                         # one key of a pair says what the other does
            for p, q in ((a, b), (b, a)):
                if p in found["TAPS"] and q in self.went and q not in found["TAPS"]:
                    found["TAPS"][q] = tuple(-v for v in found["TAPS"][p])
        self.effect = {k: v for k, v in found["TAPS"].items() if k in self.went}
        square = [max((abs(v[i]) for v in self.effect.values()), default=0) for i in (0, 1)]
        self.step = [s or 1e9 for s in square]

    def view(self, frame, jpeg):
        """After each look of the tracker: the picture's squares, and the things on them go into the film, so that learned programs can know of them."""
        if self.squares and jpeg is not None:
            me = self._me([frame])
            self.squares.see(jpeg, me and me[2:4])
            return self.squares.things(frame["o"])
        return []

    def _cell(self, x, y):
        if self.squares:
            return self.squares.cell(x, y)
        return round(x / self.step[0]), round(y / self.step[1])

    # ---- touching things -----------------------------------------------------------------------------------------------
    def _choose(self, film, me, roles):
        some, best = self._things(film, me, roles), []
        count, start, ways = Counter(o[1] for o in some), self._cell(me[2], me[3]), self._ways(me)[0]
        for o in some:
            kind, role, size = o[1], roles.get(o[1]), max(me[4:6])
            danger = role in DANGER or o[0] in self.bad
            most = 1 if danger and not self.found.get(kind, {}).get("score") else AGAIN if self.found.get(kind, {}).get("score") else TOUCHES
            if o[0] == me[0] or o[1] == me[1] or role in SKIP or count[kind] > MANY or max(o[4:6]) > BIG * size or max(o[4:6]) < .2 * size or self.found.get(kind, {}).get("end"):
                continue
            if self.done[kind] >= most or self.given_up[kind] >= 2 or not (0 < o[2] < self.size[0] and 0 < o[3] < self.size[1]) or self._meets(me, o):
                continue
            way = min((v for c, v in ways.items() if self._stands(me, start, c, o)), default=None)      # by the way there is, in steps
            if way is None:
                continue
            moves = bool(self.squares) and self.squares.movers[int(kind[1:])] >= 3
            best.append((way - 1000 * bool(self.found.get(kind, {}).get("score")) + 8 * self.done[kind] + 8 * self.given_up[kind] + 5 * moves + 8 * danger - 4 * (role in GOOD), str(o[0]), o))
        return min(best)[2] if best else None

    def _things(self, film, me, roles):
        """What there is to go to, as objects of the film: its own, or the odd squares. bad: the squares on which something called dangerous stands."""
        self.bad = set()
        if not self.squares:
            return film[-1]["o"]
        bad, (sx, sy) = [o for o in film[-1]["o"] if roles.get(o[1]) in DANGER], self.step
        out = []
        for c, n in self.squares.odd():
            if self.squares.free and not any(self.squares.at.get((c[0] + i, c[1] + j)) in self.squares.free for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                continue                                           # no known floor beside it: a number in the status line, say
            o = [f"s{n}:{c[0]}:{c[1]}", f"s{n}", *self.squares.middle(c), .9 * sx, .9 * sy]
            out.append(o)
            if any(self._meets(o, b) for b in bad):
                self.bad.add(o[0])
        return out

    @staticmethod
    def _meets(a, b):
        """More than side by side: on it."""
        return abs(a[2] - b[2]) < .35 * (a[4] + b[4]) and abs(a[3] - b[3]) < .35 * (a[5] + b[5])

    def _touch(self, film, now, me, roles):
        if self.aim:
            it, since = self.aim
            fresh = {o[0]: o for o in self._things(film, me, roles)}.get(it[0])
            for d in film[-40:]:                                   # on the way, too
                a, b = (next((o for o in d["o"] if o[0] == i), None) for i in (me[0], it[0]))
                if d["f"] >= since and a and (b or self.squares) and self._meets(a, b or it):
                    self._touched(it[1], now)
                    break
            else:
                if not fresh or now > self.aim_till or self.stuck >= 6:
                    self.given_up[it[1]] += bool(fresh)
                    self.aim, self.stuck = None, 0
                else:
                    self.aim = fresh, since
        if self.aim is None:
            if any(now < a[1] + SEEN for a in self.pending):       # what did the last one bring?
                self.until = now + 4
                return []
            pick = self._choose(film, me, roles)
            if pick is None and self.pending:
                self.until = now + 4
                return []
            if pick is None:
                return self._end("nothing left to touch")
            self.aim, self.aim_till, self.stuck = (pick, film[-1]["f"]), now + EACH_S * FPS, 0
        go = self._path(me, self.aim[0])
        if not go:
            self.given_up[self.aim[0][1]] += 2 if self.squares else 1      # no way there now
            self.aim, self.until = None, now + 1
            return []
        if self.squares:
            c, self.scene = self._cell(me[2], me[3]), self.squares.scene
            self.into = self.squares.at.get(tuple(c[i] + round(self.effect[go[0]][i] / self.step[i]) for i in (0, 1)))
        return self._press(film, now, *go)

    def _touched(self, kind, now):
        self.done[kind] += 1
        self.pending.append((kind, now, None))
        self.mark, self.aim = kind, None

    def _points(self, reading, now):
        """Whether points came after the touches; for its own choice of what to touch next. The learner reads the film."""
        f, score, _ = reading
        if score is not None:
            self.scores[f] = score
        for a in [a for a in self.pending if f >= a[1] + SEEN]:
            self.pending.remove(a)
            before, after = [v for t, v in self.scores.items() if a[1] - 60 <= t < a[1] - 14], [v for t, v in self.scores.items() if a[1] <= t <= a[1] + SEEN + 12]
            what = "score" if before and after and max(after) > max(before) else "nothing"
            self.found.setdefault(a[0], Counter())[what] += 1

    def died(self):
        """A run ended: what was touched just before is not touched again."""
        for a in self.pending:
            self.found.setdefault(a[0], Counter())["end"] += 1
        self.pending, self.aim = [], None

    def _ways(self, me):
        """{square: how far}, {square: the first key} from where the player is, round those that stopped it or look like one that did. What is not known counts as free, but far."""
        start, look = self._cell(me[2], me[3]), self.squares and self.squares.at
        far, keys, todo = {}, {}, [(0.0, 0, start, None)]
        while todo and len(far) < 4000:
            cost, _, c, first = heapq.heappop(todo)
            if c in far:
                continue
            far[c], keys[c] = cost, first
            for k, (dx, dy) in self.effect.items():
                n = c[0] + round(dx / self.step[0]), c[1] + round(dy / self.step[1])
                x, y = me[2] + (n[0] - start[0]) * self.step[0], me[3] + (n[1] - start[1]) * self.step[1]
                seen = look.get(n) if look else None
                if n in far or (c, k) in self.blocked or not (0 < x < self.size[0] and 0 < y < self.size[1]) or look and seen in self.squares.wall:
                    continue
                heapq.heappush(todo, (cost + (1 if not look or seen in self.squares.free else 2.5), len(far) * 10 + len(todo), n, first or k))
        return far, keys

    def _stands(self, me, start, c, it):
        """Whether the player would be on a thing when it stands on a square."""
        return self._meets([0, 0, me[2] + (c[0] - start[0]) * self.step[0], me[3] + (c[1] - start[1]) * self.step[1], *me[4:6]], it)

    def _path(self, me, it):
        far, keys = self._ways(me)
        start = self._cell(me[2], me[3])
        there = [(v, c) for c, v in far.items() if keys[c] and self._stands(me, start, c, it)]
        return (keys[min(there)[1]], TAP, REST - 2) if there else None

    def summary(self):
        return dict(over=self.why or "still on", squares=self.squares and dict(size=[round(float(s), 1) for s in self.squares.step], looks=len(self.squares.looks), floor=len(self.squares.free), wall=len(self.squares.wall)), player=self.player, finds=len(self.finds), seconds=round(self.played / FPS, 1), presses=self.presses, step=self.step and [round(s, 1) if s < 1e9 else None for s in self.step],
                    keys={k: [round(q, 2) for q in v] for k, v in self.effect.items()}, touched=dict(self.done), given_up=dict(self.given_up), brought={k: dict(v) for k, v in self.found.items()})
