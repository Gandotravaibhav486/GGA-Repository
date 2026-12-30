"""What the exploring found, told to the model that plays: one picture with the player and one or more of each kind of thing marked by letters, what each key does, what came of
each touch, and the game's description. It is asked once for the way to make points, and again when more was found out. Its answer goes into every later prompt, and the
exploring goes to things in the order it gives. Knows no game."""
import json
import re
import threading

import cv2
import numpy as np

from gga_agent.explore import REAL

KINDS, EACH, SIDE, TRIES = 8, 4, 1024, 3              # kinds marked at most, things marked per kind; longest side of the picture sent; questions that may fail
LEFT_OUT = {"text", "scenery", "platform", "cursor", "projectile", "player"}
COLOURS = [(60, 230, 255), (255, 160, 60), (110, 255, 110), (255, 110, 255), (80, 150, 255), (255, 255, 90), (170, 120, 255), (200, 200, 200)]
WAYS = {(-1, 0): "left", (1, 0): "right", (0, -1): "up", (0, 1): "down"}
ASK = """This is one moment of a browser game that is being played. It was tried out for a while; use the brief and what was found to plan how to make the most points.

Brief: {description}
Controls: {controls}
Marked in the picture: {marked}.
Found by trying: {found}

Say what each lettered thing is by the brief, which of them to go for and in what order so that the score as the brief counts it grows most, and which to keep away from.
Answer with ONE JSON object and nothing else:
{{"things":{{"A":"what it is"}},"go_for":["A"],"avoid":["B"],"strategy":"at most 40 words: what to do, in order, and when to change. Name things by what they are, not by letter: the letters are only in this picture"}}"""


def way(v):
    x, y = v
    return WAYS[(int(np.sign(x)), 0) if abs(x) >= abs(y) else (0, int(np.sign(y)))]


def kinds(e, film, roles):
    """{kind: [objects]} worth a letter: what was touched first, then what there is fewest of."""
    d, out = film[-1], {}
    real = lambda k: not k.startswith("s") or e.views[int(k[1:])] >= REAL
    # in a game of squares the odd squares are the things; elsewhere the tracker's boxes the vision model gave a part to: the rest is often background
    objects = e._things(film, e._me(film) or [0] * 6, roles) if e.squares else [o for o in d["o"] if o[1] in roles]
    for o in objects:
        taken = any(abs(o[2] - q[2]) < .3 * (o[4] + q[4]) and abs(o[3] - q[3]) < .3 * (o[5] + q[5]) for some in out.values() for q in some)     # the tracker's box and the square of one thing
        if o[0] != d["me"] and roles.get(o[1]) not in LEFT_OUT and real(o[1]) and not taken:
            out.setdefault(o[1], []).append(o)
    order = sorted((k for k, some in out.items() if len(some) <= 14), key=lambda k: (not e.done[k], roles.get(k) is None and not k.startswith("s"), len(out[k]), k))
    return {k: out[k] for k in order[:KINDS]}


def draw(jpeg, size, me, some):
    """The picture with a box and a letter on each thing, "YOU" on the player."""
    im = cv2.imdecode(np.frombuffer(jpeg, np.uint8), 1)
    k = min(1.0, SIDE / max(size))
    im = cv2.resize(im, (round(size[0] * k), round(size[1] * k)), interpolation=cv2.INTER_AREA)

    def mark(o, text, colour):
        x, y, w, h = (v * k for v in o[2:6])
        a, b = (round(x - w / 2 - 3), round(y - h / 2 - 3)), (round(x + w / 2 + 3), round(y + h / 2 + 3))
        cv2.rectangle(im, a, b, colour, 2)
        at = (max(0, min(im.shape[1] - 14 * len(text), a[0])), a[1] - 5 if a[1] > 20 else b[1] + 18)
        cv2.putText(im, text, at, cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 4)
        cv2.putText(im, text, at, cv2.FONT_HERSHEY_SIMPLEX, .6, colour, 2)
    for n, things in enumerate(some.values()):
        for o in things[:EACH]:
            mark(o, chr(65 + n), COLOURS[n])
    if me:
        mark(me, "YOU", (255, 255, 255))
    return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()


def found(e, names):
    """What the exploring knows, in words. names: {kind: letter}"""
    out = []
    if e.step and e.effect:
        out += [f"{k} moves YOU one step {way(v)}" for k, v in e.effect.items()]
    elif e.player:
        out.append(f"YOU answer the keys {', '.join(e.keys)}, which are held, not tapped")
    for k, name in names.items():
        got, n = e.found.get(k, {}), e.done[k]
        if got.get("score"):
            out.append(f"touching {name} brought points at once")
        elif got.get("end"):
            out.append(f"the run ended just after touching {name}")
        elif e.later[k]:
            out.append(f"touching {name} brought nothing at once, but points came later in that run")
        elif n:
            out.append(f"touching {name} brought no points")
        elif e.step:
            out.append(f"{name} was not touched yet")
    return "; ".join(out) or "nothing certain"


def steady(e):
    """No fading or changing screen: hardly any square looks like nothing seen before."""
    if not e.squares:
        return True
    odd = e.squares.odd()                                      # none at all while one level fades into another
    return bool(odd) and sum(e.views[n] < REAL for _, n in odd) <= 3


class Lesson:
    def __init__(self, info, say):
        self.info, self.say = info, say                        # say(jpeg, text, tokens) -> the model's reply
        self.lock, self.busy, self.asked, self.failed, self.knew, self.why = threading.Lock(), False, 0, 0, None, None
        self.plan, self.picture, self.marks = {}, None, []

    def due(self, e):
        """Whether there is something new to tell: after the exploring, and after each later turn of it that touched a new kind or saw new points."""
        knows = (e.player, tuple(sorted(e.done)), tuple(sorted(k for k, v in e.found.items() if v.get("score"))), tuple(sorted(k for k, n in e.later.items() if n)))
        return e.over and not self.busy and self.failed < TRIES and knows != self.knew and knows

    def start(self, e, film, pics, roles):
        """Asks in a thread of its own when it is due. The film's last picture must be of play."""
        knows = self.due(e)
        jpeg = pics.get(film[-1]["f"]) if knows and film else None
        if jpeg is None or (not steady(e) or e.player and not e._me(film)) and e.asks < 200:       # not for ever: some screens never rest, and the player may be out of sight
            e.asks += knows is not False and jpeg is not None
            return False
        self.busy = True
        some = kinds(e, film, roles)
        me = e._me(film)
        if me and e.squares:                                   # the tracker's box may take in the floor around it
            me = [*me[:4], .9 * e.step[0], .9 * e.step[1]]
        if not some and (e.squares or not me):
            self.busy = False
            return False
        threading.Thread(target=self._ask, args=(e, jpeg, me, some, knows), daemon=True).start()
        return True

    def _ask(self, e, jpeg, me, some, knows):
        try:
            names = {k: chr(65 + n) for n, k in enumerate(some)}
            size = [self.info["width"], self.info["height"]]
            picture = draw(jpeg, size, me, some)
            marked = ", ".join((["YOU (the player)"] if me else []) + [f"{n} ({len(some[k])} of them)" for k, n in names.items()])
            text = ASK.format(description=self.info["description"], controls=self.info["controls"], marked=marked, found=found(e, names))
            self.picture, self.marks = picture, [dict(kind=k, name=n, at=[[round(v) for v in o[2:6]] for o in some[k][:EACH]]) for k, n in names.items()] + ([dict(kind="me", name="YOU", at=[[round(v) for v in me[2:6]]])] if me else [])
            self.asked += 1
            plan = self.read(self.say(picture, text, 400), names)
            with self.lock:
                self.plan, self.knew = plan, knows
            e.wanted, e.shunned = plan["go_for"], set(plan["avoid"])
        except Exception as exc:
            self.failed, self.why = self.failed + 1, f"{type(exc).__name__}: {exc}"[:160]
        finally:
            self.busy = False

    @staticmethod
    def read(reply, names):
        """{things, go_for, avoid, strategy}, letters turned back into kinds. ValueError when there is no usable answer."""
        d = json.loads(re.search(r"\{.*\}", reply, re.S)[0]) if re.search(r"\{.*\}", reply, re.S) else None
        if not isinstance(d, dict) or not isinstance(d.get("strategy"), str) or not d["strategy"].strip():
            raise ValueError("no strategy")
        kind = {n: k for k, n in names.items()}
        some = lambda key: list(dict.fromkeys(kind[n] for n in (d.get(key) if isinstance(d.get(key), list) else []) if isinstance(n, str) and n in kind))
        things = {n: str(v)[:40] for n, v in (d.get("things") if isinstance(d.get("things"), dict) else {}).items() if n in kind}
        go = some("go_for")
        return dict(things=things, go_for=go, avoid=[k for k in some("avoid") if k not in go], strategy=" ".join(d["strategy"].split())[:300])

    def notes(self):
        """For every later prompt."""
        with self.lock:
            p = self.plan
        if not p:
            return ""
        return "plan: " + p["strategy"]

    def summary(self):
        with self.lock:
            return dict(asked=self.asked, failed=self.failed, why=self.why, plan=self.plan, marks=self.marks)
