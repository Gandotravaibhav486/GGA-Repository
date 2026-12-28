"""What ends a run, beyond what the player touches. Two things the host project's film lacks (28 Dec 2026):

1. Something that runs out. Many games end a run when a battery, health, fuel or the time is used up. The model is asked once what that is in this game, and then for its
   value a few times a second. Programs get it as an object of kind "meter" outside the screen whose width .w is the amount left; how fast it drains by itself, per
   frame and per press of a key, is measured, and a rule fitted to that ends the run when it is used up. What else changes it is for the model's events() to say.
2. Ends that never happened. The reader sometimes takes a hint, a dialog or a moved camera for the end of a run. When play goes on afterwards with the picture as it was,
   the score not fallen and the meter not refilled, no run has ended there.

Everything is learned while the game is played; nothing here knows a game."""
import json
import re
import threading

import cv2
import numpy as np
from scipy.optimize import nnls
from sim import events as E

METER, KIND, AWAY = -7, "meter", -1000.0          # id, kind and place of the object that stands for the meter
FEW, KINDS, GAPS, SPREAD = 10, 3, 40, 5           # readings and different values a meter must have shown; most frames between two readings in a row; readings between those compared
LATE = (0, 1, 2, 4, 6)                            # frames after a press at which the screen may show what it cost
OUT = .15                                         # share of its largest value to which a meter must have fallen at an end that it explains

NAME = """This is a screenshot of a browser game.
Brief: {description}
Controls: {controls}
Does a run of this game end when something shown on the screen is used up (for example battery, health, lives, fuel, energy, oxygen or time left)? Money or points do not count.
Answer with one JSON object and nothing else:
{{"name": <what it is called on the screen or in the brief, or null if there is no such thing or it is not visible>, "shown": <"number", "bar" or "icons">}}"""
READ = """This is a screenshot of a browser game.
Brief: {description}
How much {name} does the player have left right now? It is shown as {how}.
Answer with one JSON object and nothing else:
{{"left": <a number, or null if it is not visible>}}"""
HOW = dict(number="a number: give the current amount exactly as written, not the maximum", bar="a bar: give the filled part in percent, 0 to 100", icons="icons: count those that are left")


def said(text, key):
    """The value of `key` in the reply's JSON object, or ValueError."""
    for m in re.finditer(r"\{[^{}]*\}", text):
        try:
            d = json.loads(m[0])
        except ValueError:
            continue
        if key in d:
            return d
    raise ValueError("no usable object in the reply")


def named(text):
    """(name, how it is shown) or None when nothing runs out."""
    d = said(text, "name")
    name = d["name"]
    if not isinstance(name, str) or not name.strip() or name.strip().lower() in ("null", "none"):
        return None
    return re.sub(r"[^\w %/-]", "", name).strip()[:30], d.get("shown") if d.get("shown") in HOW else "number"


def amount(text):
    """The reading as a number, or None when it is not visible."""
    v = said(text, "left")["left"]
    if isinstance(v, str) and (m := re.search(r"-?\d+(\.\d+)?", v)):
        v = float(m[0])
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1e6 else None


def presses(film):
    """Per frame: how many keys or buttons went down there."""
    held = lambda d: set(d["keys"]) | ({"mouse"} if d["mouse"] and d["mouse"][2] else set())
    return [0] + [len(held(b) - held(a)) for a, b in zip(film, film[1:])]


def steady(levels):
    """Readings without the slips: a value that disagrees with both neighbours, which agree with each other, is a misreading."""
    at, out = sorted(levels), dict(levels)
    for a, b, c in zip(at, at[1:], at[2:]):
        x, y, z = levels[a], levels[b], levels[c]
        if c - a <= 2 * GAPS and abs(y - (x + z) / 2) > 2 * abs(x - z) + max(2, .1 * max(x, z)):
            del out[b]
    return out


class Meter:
    """How the amount left goes down by itself, from readings {frame: value}, and what a film looks like with it."""

    def __init__(self, name, levels):
        self.name, self.levels = name, steady({f: v for f, v in levels.items() if v is not None})
        self.rate, self.cost, self.floor, self.explains, self.top = 0.0, 0.0, None, 0.0, max(self.levels.values(), default=0.0)

    def known(self):
        return len(self.levels) >= FEW and len(set(self.levels.values())) >= KINDS

    def fit(self, film):
        """Drain per frame and per press from pairs of readings within a run, then the level at which runs ended. `film` has "dead" marked."""
        index, push = {d["f"]: i for i, d in enumerate(film)}, np.cumsum(presses(film))
        dead = np.cumsum([bool(d.get("dead")) for d in film])
        at, best = [f for f in sorted(self.levels) if f in index], None
        for late in LATE:                                    # the screen shows a press some frames later
            r = self._drain(film, at, index, dead, lambda i: push[min(max(i - late, 0), len(push) - 1)])
            if r and (best is None or r[0] < .9 * best[0]):
                best = r
        if best:
            self.rate, self.cost = best[1:]
        now, dead = self.along(film), [bool(d.get("dead")) for d in film]
        last = [now[e - 1] for e in range(1, len(film)) if dead[e] and not dead[e - 1] and now[e - 1] is not None]
        low = [v for v in last if v <= OUT * self.top]
        self.explains, self.floor = len(low) / len(last) if last else 0.0, 0.0 if not last else -1.0       # -1: runs ended, but never because of this
        if low:                                              # the level that best tells the last moments of runs from the others, a second ahead as programs are judged
            near, calm = E.tests(film)
            then = lambda s: max(0.0, now[s] - self.rate * E.WITHIN - self.cost * float(push[s + E.WITHIN] - push[s]))
            a, b = [then(s) for s in near if now[s] is not None and now[s + E.BEFORE - 1] is not None and now[s + E.BEFORE - 1] <= OUT * self.top], [then(s) for s in calm if now[s] is not None]
            tries = sorted({0.0, *(v for v in a if v <= OUT * self.top)})
            self.floor = max(tries, key=lambda v: (round(sum(x <= v for x in a) / max(1, len(a)) - sum(x <= v for x in b) / max(1, len(b)), 3), -v))
        return self

    def _drain(self, film, at, index, dead, pushed):
        """(error, drain per frame, per press), or None when there is too little to tell."""
        for apart in (SPREAD, 1):                            # far apart first: a press or a reading that is a few frames off matters less there
            rows, drop = [], []
            for n in range(len(at) - apart):
                part = at[n:n + apart + 1]
                i, j = index[part[0]], index[part[-1]]
                if dead[j] == dead[i] and not film[i].get("dead") and all(y - x <= GAPS and self.levels[y] <= self.levels[x] for x, y in zip(part, part[1:])):
                    rows.append([j - i, pushed(j) - pushed(i)])
                    drop.append(self.levels[part[0]] - self.levels[part[-1]])
            if len(rows) >= FEW:
                break
        if len(rows) < FEW // 2:
            return None
        A, y = np.array(rows, float), np.array(drop, float)

        def solve(columns):
            """Least squares without the pairs that lost far more or less: a hit or something picked up between them."""
            w, keep = np.zeros(2), np.ones(len(y), bool)
            for _ in range(4):
                w[columns] = nnls(A[keep][:, columns], y[keep])[0]
                off = np.abs(y - A @ w)
                keep = off <= max(3 * float(np.median(off)), .5)
            return float(np.mean(np.minimum(off, 3 * float(np.median(off)) + .5))), w
        one, both = min((solve([k]) for k in (0, 1)), key=lambda r: r[0]), solve([0, 1])
        e, w = one if one[0] <= 1.25 * both[0] + .05 else both       # one cause is enough unless two explain much more
        return e, float(w[0]), float(w[1])

    def along(self, film):
        """The amount left at every frame as known then: the newest reading less the drain since; None before the first of a run."""
        out, value, since = [], None, 0
        for d, p in zip(film, presses(film)):
            if d["f"] in self.levels:
                value, since = self.levels[d["f"]], d["f"]
            elif value is not None:
                value = max(0.0, value - self.rate - self.cost * p) if d["f"] - since <= 3 * GAPS else None
            out.append(value)
        return out

    def add(self, film):
        """The film with the meter among the objects."""
        return [d if v is None else dict(d, o=[*[o for o in d["o"] if o[0] != METER], thing(v)]) for d, v in zip(film, self.along(film))]


def carry(film, level, n=21):
    """The last n frames of a film with the newest reading [frame, value, drain per frame, per press] brought up to date; as they are when it is too old."""
    f, value, rate, cost = level
    past, push = film[-n:], presses(film[-3 * GAPS:])
    if not past or past[-1]["f"] - f > 3 * GAPS:
        return past
    now, at = value, {}
    for d, p in zip(film[-3 * GAPS:], push):
        now = max(0.0, now - rate - cost * p) if d["f"] > f else value
        at[d["f"]] = now
    return [dict(d, o=[*d["o"], thing(at[d["f"]])]) for d in past]


def thing(v):
    return [METER, KIND, AWAY, AWAY, round(float(v), 2), 1.0, 0.0, 0.0]


def without(film):
    return [dict(d, o=[o for o in d["o"] if o[0] != METER]) if any(o[0] == METER for o in d["o"]) else d for d in film]


# the rule that ends a run when the meter is used up, around whatever events() the model wrote
RULE = '''
def events(was, state, keys, mouse):
    written_events(was, state, keys, mouse)
    meter = next((o for o in state.objects if o.kind == "meter"), None)
    held = set(keys) | ({"mouse"} if mouse and mouse[2] else set())
    before = state.extra.get("meter_held")
    state.extra["meter_held"] = held
    if meter is None:
        return
    new = len(held - before) if before is not None else 0
    meter.w = max(0.0, meter.w - %(rate)r - %(cost)r * new)
    if meter.w <= %(floor)r + 1e-9 and state.extra.get("meter_was", 1e18) > %(floor)r:
        state.dead = True
    state.extra["meter_was"] = meter.w
'''
NOTHING = "def events(was, state, keys, mouse):\n    return\n"


def ruled(part, meter):
    """The model's events() with the meter's rule around it, as the source of a new events(); None when it cannot be read."""
    import ast

    from sim.join import Rename, tops
    try:
        tree = ast.parse(part)
        if "events" not in tops(tree):
            return None
        return ast.unparse(Rename({"events": "written_events"}).visit(tree)) + "\n" + RULE % dict(rate=round(meter.rate, 5), cost=round(meter.cost, 5), floor=round(0.0 if meter.floor is None else meter.floor, 3))
    except (SyntaxError, ValueError, RecursionError):
        return None


def words(meter, film):
    """What the model is told about the meter, for its events()."""
    now, dead = meter.along(film), [bool(d.get("dead")) for d in film]
    ends = [e for e in range(1, len(film)) if dead[e] and not dead[e - 1] and now[e - 1] is not None]
    at, jumps = [i for i, d in enumerate(film) if d["f"] in meter.levels and not d.get("dead")], []
    for a, b in zip(at, at[1:]):
        change = meter.levels[film[b]["f"]] - meter.levels[film[a]["f"]] + meter.rate * (b - a)
        if b - a <= GAPS and not any(dead[a:b]) and abs(change) > max(2, .06 * meter.top):
            me = next((o for o in film[b]["o"] if o[0] == film[b]["me"]), None)
            jumps.append(f"{change:+.0f} at about t={b}" + (f", player at ({me[2]:.0f},{me[3]:.0f})" if me else ""))
    return f"""
WHAT RUNS OUT: "{meter.name}". It is in state.objects as an object of kind "meter" outside the screen; its width .w is the amount left (largest seen: {meter.top:.0f}).
By itself it goes down {meter.rate:.3g} per frame and {meter.cost:.3g} per new key press. {"This drain, and the end of the run when it is used up, are ALREADY DONE for you: do not write them again." if meter.floor is None or meter.floor >= 0 else "This drain is ALREADY DONE for you. The ends seen so far did not come from using it up."}
Left at the ends of runs: {', '.join(f'{now[e - 1]:.0f}' for e in ends[:12]) or 'no end seen'}.
Write only what else changes it, by changing its .w (picking something up, being hit, leaving the track). Sudden changes seen: {'; '.join(jumps[:10]) or 'none'}.
"""


# ---- ends that never happened ----------------------------------------------------------------------------------------------------------------------------
SIZE, STEP, LEAST = (320, 200), 20, .002          # the grey copy; grey levels that count as another colour; share of changed pixels that never counts
SAME, NEARER, PAIRS = 1.5, .9, 16                 # times the usual change that still counts as unchanged; "nearer to an opening than before"; pairs that say what is usual


def small(jpeg):
    return cv2.resize(cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_2), SIZE, interpolation=cv2.INTER_AREA).astype(np.int16)


def happened(film, picture, levels=None, openings=None):
    """The film with ends taken out after which play simply went on, and the frames of those ends. picture(frame number) -> small() or None.
    openings: {frame: small()} of how runs began, kept by the caller from one call to the next.

    An end is taken out only when everything says that nothing happened: play goes on, the score has not fallen, the meter has not refilled, the picture has not changed
    more than it usually does in that time, and it is no nearer to the opening of a run than before. Whatever cannot be told counts for the end."""
    dead, levels, openings = [bool(d.get("dead")) for d in film], levels or {}, {} if openings is None else openings
    out, gone, cache, common, top = list(film), [], {}, {}, max((levels or {}).values(), default=0)

    def look(i):
        if i not in cache:
            cache[i] = picture(film[i]["f"])
        return cache[i]

    def far(a, b):
        return None if a is None or b is None or a.shape != b.shape else float((np.abs(a - b) > STEP).mean())

    def usual(gap):
        if gap not in common:
            some = [i for i in range(0, len(film) - gap) if not any(dead[i:i + gap + 1])]
            v = [x for i in some[::max(1, len(some) // PAIRS)][:PAIRS] if (x := far(look(i), look(i + gap))) is not None]
            common[gap] = float(np.median(v)) if len(v) >= 5 else None
        return common[gap]

    def level(i, way):
        return next((levels[film[j]["f"]] for j in range(i, i + way * GAPS, way) if 0 <= j < len(film) and not dead[j] and film[j]["f"] in levels), None)

    def went_on(e, back):
        a, b = film[e - 1].get("score"), next((film[j]["score"] for j in range(back, min(back + 15, len(film))) if not dead[j] and film[j].get("score") is not None), None)
        if a is not None and b is not None and b < a:
            return False
        x, y = level(e - 1, -1), level(back, 1)
        if x is not None and y is not None and y > x + .3 * top:
            return False
        after = min(back + 2, len(film) - 1)
        was, now, change = look(e - 1), look(after), far(look(e - 1), look(after))
        near = [(far(now, o), far(was, o)) for f, o in sorted(openings.items())[-4:] if f < film[e]["f"]]
        if change is None or not near or None in near[0] or usual(after - e + 1) is None:
            return False
        return change <= max(LEAST, SAME * usual(after - e + 1)) and min(a for a, _ in near) >= NEARER * min(b for _, b in near)

    def opened(i):
        i = min(i + 2, len(film) - 1)
        if (pic := look(i)) is not None and not any(abs(film[i]["f"] - f) < GAPS for f in openings):
            openings[film[i]["f"]] = pic
    for i in range(1, len(film)):
        if dead[i - 1] and not dead[i] and not any(dead[j] and not dead[j - 1] for j in range(1, i)):
            opened(i)                                        # the first run in the film
        if dead[i] and not dead[i - 1]:
            back = next((j for j in range(i, len(film)) if not dead[j]), None)
            if back is None:
                continue                                     # nothing after it that could say otherwise
            if went_on(i, back):
                for j in range(i, back):
                    out[j] = dict(out[j], dead=False)
                gone.append(i)
            else:
                opened(back)
    return out, gone


def apart(frames, least=12):
    """Frames in order without those that say the same thing a little later: an end moves by a few frames as more is read."""
    out = []
    for f in sorted(frames):
        if not out or f - out[-1] >= least:
            out.append(f)
    return out[-150:]


def reading(Host, chat, meter=True, real=True):
    """The host's Referee, which reads the screen while the game is played, with the meter read beside the score and ends that never happened taken out."""
    from agents.llm import image_part

    class Referee(Host):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.what, self.asks, self.levels, self.meter, self.reading = None, 0, {}, None, False
            self.openings, self.guard, self.dropped, self.kept, self.unread = {}, threading.Lock(), set(), set(), 0

        def offer(self, now):
            super().offer(now)
            r = self.last()
            f = now // 12 * 12
            if not meter or self.reading or f in self.levels or f not in self.w.pics or r is None or not r[2] or self.what is None and self.asks >= 4:
                return
            self.reading = True
            threading.Thread(target=self._level, args=(f,), daemon=True).start()

        def _level(self, f):
            """One question at a time; the first ones find out what runs out in this game, if anything."""
            say = lambda text, n: chat([{"role": "user", "content": [image_part(self.w.pics[f]), {"type": "text", "text": text}]}], n)
            try:
                if self.what is None:
                    self.asks += 1
                    self.what = named(say(NAME.format(description=self.info["description"], controls=self.info["controls"]), 60))
                else:
                    self.levels[f] = amount(say(READ.format(description=self.info["description"], name=self.what[0], how=HOW[self.what[1]]), 30))
            except Exception:                                # no answer or a useless one: this frame stays unread
                self.unread += 1
            finally:
                self.reading = False

        def review(self, frames, ask=False):
            film, ends = super().review(frames, ask)
            if not film or "dead" not in film[0]:
                return film, ends
            levels = {f: v for f, v in dict(self.levels).items() if v is not None}
            if real:
                pic = lambda f: small(self.w.pics[f]) if f in self.w.pics else None
                with self.guard:
                    film, gone = happened(film, pic, levels, self.openings)
                    gone = {film[i]["f"] for i in gone}
                    self.dropped |= gone
                ends = [e for e in ends if e not in gone]
            self.kept |= set(ends)
            if meter and self.what:
                m = Meter(self.what[0], levels)
                self.meter = m.fit(film) if m.known() else None
                film = self.meter.add(film) if self.meter else film
            return film, ends

        def level(self):
            """[frame, amount, drain per frame, per press] of the newest reading, or None."""
            m, seen = self.meter, {f: v for f, v in dict(self.levels).items() if v is not None}
            return [max(seen), seen[max(seen)], m.rate, m.cost] if m and seen else None

        def found(self):
            m = self.meter
            return dict(what=self.what, readings=len(self.levels), unread=self.unread, dropped_ends=len(self.dropped), dropped_at=apart(self.dropped), kept_at=apart(self.kept),
                        **(dict(per_frame=round(m.rate, 4), per_press=round(m.cost, 3), floor=m.floor, explains=round(m.explains, 2), top=m.top) if m else {}))
    return Referee
