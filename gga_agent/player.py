"""Finds the player: the host project's guided tracker, asked while the game is played, and one lasting identity for whatever it follows.

The tracker alone picks the thing that answers the inputs best. In games that move in steps, boxes smear and change hands at every step, and it may settle on a patch of floor.
Here the vision model names the player and what is scenery (perception/guided.py of the host project, as frozen for its fair test: without following the look and without insisting).
The named player's picture is then searched for around its last place on every frame, so that it is found again after a step; where the picture is not clearly there, the box counts.
A step often gives the player a new box; programs are judged on things followed for a second, so the player keeps its id and kind for as long as it does not jump away.
Nothing waits for an answer: questions are asked in the background, and an answer is used on the next look."""
import math
import threading
from dataclasses import replace
from queue import Empty, SimpleQueue

import cv2
import numpy as np
from agents import llm
from bench.label_test import ASK, MISSING, group, number, parse
from perception.guided import CLEAR, LIKE, Guided
from perception.watch import Watch

from .colours import Colours
from .switches import COLOUR

FIRST, QUICK, SLOW = 40, 80, 480           # frames: first question, between quick ones, between reasoned ones (as in the fair test)
EARLY, RARE = 1200, 3                      # after a minute questions come this many times less often
SPAN, NEAR = 2.6, 1.5                      # sizes around the last place that are searched; sizes within which picture and box mean the same thing
PROVED = 20                                # frames in which the colours must have been found before they may say that something is not the player
PALE = 60                                  # frames without its colours in which something that goes on where the player was still counts as the player
PROVEN = 4.0                               # proof (z) that a box answers the inputs, as the tracker itself asks for
OWN, STAY, GAP = 5_000_000, 2.5, 20        # ids for the player; sizes it may move from one look to the next; frames it may be out of sight


class Player(Guided):
    """Guided, with the player under an id of its own in .tracks and .player."""

    def __init__(self, width, height):
        super().__init__(width, height)
        self.follow_look = self.insist = False
        self.own, self.last = OWN, None                          # id; (frame, x, y, size, kind) where it was last seen
        self.colours, self.agreed = Colours() if COLOUR else None, None      # and the box last known to have the player's colours
        self.coloured = 0                                        # frame in which they were last found
        self.spot, self.boxed, self.seen_look = None, None, 0    # last place by its picture; the box that stands for it; frames the picture was found

    @property
    def kinds(self):
        return self.base.kinds

    def _find(self, x, y):
        """(x, y, w, h) of the named player by its picture around a place, or None when it is not clearly there."""
        best, k = None, self.k
        for look in self.looks:
            h, w = look.shape[:2]
            r = SPAN * max(w, h)
            x0, y0 = max(0, round(x / k - w / 2 - r)), max(0, round(y / k - h / 2 - r))
            area = self.im[y0:max(0, round(y / k + h / 2 + r)), x0:max(0, round(x / k + w / 2 + r))]
            if area.shape[0] < h or area.shape[1] < w:
                continue
            d = cv2.matchTemplate(area, look, cv2.TM_SQDIFF) / (w * h)
            low, _, (i, j), _ = cv2.minMaxLoc(d)
            usual = float(np.median(d))
            d[max(0, j - round(.6 * h)):j + round(.6 * h) + 1, max(0, i - round(.6 * w)):i + round(.6 * w) + 1] = np.inf
            if low < LIKE * usual and low < CLEAR * float(d.min()) and (best is None or low / usual < best[0]):
                best = low / usual, ((x0 + i + w / 2) * k, (y0 + j + h / 2) * k, w * k, h * k)
        return best and best[1]

    def named(self, q, player, roles, quick=False):
        super().named(q, player, roles, quick)
        if self.colours and player in q["ids"]:
            at = [q["at"][i] for i in q["ids"][player] if i in q["at"]]
            if len(at) == 1:                                     # several of the same look: which one is meant is not known
                self.colours.learn(q["im"], *(v / self.k for v in at[0]))

    def proved(self, seen):
        """The player as gga_agent/explore.py found it by what answers the keys: [(JPEG, (x, y, w, h))]. Stronger than an answer of the vision model."""
        for jpeg, (x, y, w, h) in seen:
            im = cv2.resize(cv2.imdecode(np.frombuffer(jpeg, np.uint8), 1), self.im.shape[1::-1], interpolation=cv2.INTER_AREA)
            self._remember(im, x, y, w, h, None)
            if self.colours:
                self.colours.learn(im, *(v / self.k for v in (x, y, w, h)), proof=True)

    def _player(self):
        self._by_picture()
        if not self.colours or not self.colours.sure:
            return
        a, k = self.player, self.k
        at = self.colours.find(self.im)
        if at is None:
            if a is None or self.colours.found < PROVED or not self.colours.unlike(self.im, a.x / k, a.y / k):
                return
            b = self.last                                        # it may flash or turn pale: its own box stays, and for a while one that goes on where it just was
            on = b and self.frame - b[0] <= 2 and self.frame - self.coloured <= PALE and math.hypot(a.x - b[1], a.y - b[2]) <= STAY * max(a.w, a.h, b[3])
            if a.id != self.agreed and not on:
                self.player = self.boxed = None                  # nobody is better than something else
            return
        self.coloured = self.frame
        x, y, w, h = (v * k for v in at)
        size = max(w, h)
        if a is not None and not a.missed and math.hypot(a.x - x, a.y - y) <= .5 * size:
            self.agreed = a.id
            return                                               # both mean the same thing; its box or picture says better where it is
        was = self.last
        n = self.frame - was[0] if was else 0
        near = was and 0 < n <= 2 and math.hypot(x - was[1], y - was[2]) <= STAY * size
        v = ((x - was[1]) / n, (y - was[2]) / n) if near else (0.0, 0.0)
        boxes = [t for t in self.base.tracks if not t.missed and math.hypot(t.x - x, t.y - y) <= .5 * size and max(t.w, t.h) < 2 * size]
        self.boxed = min(boxes, key=lambda t: math.hypot(t.x - x, t.y - y), default=None)
        self.agreed = self.boxed.id if self.boxed else None
        self.player = replace(self.boxed or self.body or self.base.tracks[0], x=x, y=y, w=w, h=h, vx=v[0], vy=v[1], missed=0)
        self.spot = x, y, self.frame

    def _by_picture(self):
        super()._player()
        a, b = self.player, self.spot
        if not self.looks or self.body is None:
            return
        x, y = (b[0], b[1]) if b else (self.body.x, self.body.y)
        at = self._find(x, y)
        if at is None and a is not None and not a.missed and math.hypot(a.x - x, a.y - y) > max(a.w, a.h):
            at = self._find(a.x, a.y)                            # lost where it was: perhaps it is where the box is
        if at is None:
            if a is not None and not a.missed:
                self.spot = a.x, a.y, self.frame
            return
        size = max(at[2:])
        far = a is not None and math.hypot(a.x - at[0], a.y - at[1]) > NEAR * size
        if far and not a.missed and not self._still(a) and self._proof(a)[1] > PROVEN:      # only a box elsewhere that clearly answers the inputs is believed instead
            self.spot = a.x, a.y, self.frame
            return
        self.seen_look += 1
        was = b if b and self.frame - b[2] <= 2 and math.hypot(at[0] - b[0], at[1] - b[1]) <= SPAN * size else None
        v = ((at[0] - was[0]) / (self.frame - was[2]), (at[1] - was[1]) / (self.frame - was[2])) if was and self.frame > was[2] else (0.0, 0.0)
        self.spot = at[0], at[1], self.frame
        like = a if a is not None else self.body
        self.player = replace(like, x=at[0], y=at[1], w=at[2], h=at[3], vx=v[0], vy=v[1], missed=0)
        self.boxed = a

    def _output(self):
        super()._output()
        self.tracks, self.boxed = [t for t in self.tracks if t is not self.boxed], None      # its own box, which may lag behind
        a = self.player
        if a is None:
            return
        size, was = max(a.w, a.h), self.last
        if was is None or self.frame - was[0] > GAP or np.hypot(a.x - was[1], a.y - was[2]) > max(40, STAY * max(size, was[3])):
            self.own, kind = self.own + 1, a.kind
        else:
            kind = was[4]
        self.last = self.frame, a.x, a.y, size, kind
        self.player = replace(a, id=self.own, kind=kind)
        self.tracks = [t for t in self.tracks if t is not a] + [self.player]


def answer(kind, text, size):
    """An answer in the form the tracker takes it; ValueError and the like when it is of no use."""
    if kind == "pointed":
        import json
        said = json.loads(text[text.index("{"):text.rindex("}") + 1])["missing"]
        return [(float(p["x"]) * size[0] / 1000, float(p["y"]) * size[1] / 1000, str(p.get("role"))) for p in said]
    who, roles = parse(text)
    return int(who) if who else None, {int(k): v for k, v in roles.items() if k}


class AskingWatch(Watch):
    """The host's film of the game, seen by Player."""

    def __init__(self, info, memory=None):
        super().__init__(info, memory)
        self.p, self.info, self.size = Player(info["width"], info["height"]), info, (info["width"], info["height"])
        self.answers, self.busy, self.due, self.closed = SimpleQueue(), set(), dict(quick=FIRST, pointed=FIRST, named=FIRST), False
        self.count = dict(asked=0, used=0, failed=0)

    def see(self, obs):
        while True:
            try:
                kind, q, said = self.answers.get_nowait()
            except Empty:
                break
            if kind == "proof":
                self.p.proved(said)
            elif kind == "pointed":
                self.p.pointed(q, said)
            else:
                self.p.named(q, *said, quick=kind == "quick")
            self.count["used"] += 1
        super().see(obs)
        self._ask()

    def _ask(self):
        f = self.done
        kinds = [k for k, t in self.due.items() if f is not None and f >= t and k not in self.busy]
        if not kinds:
            return
        q, groups, jpeg = self.p.question(), group(self.p.base.tracks, *self.size), self.pics[f]
        slower = RARE if f >= EARLY else 1
        for k in kinds:
            self.due[k] = f + slower * (SLOW if k == "named" else QUICK)
            self.busy.add(k)
            self.count["asked"] += 1
            threading.Thread(target=self._one, args=(k, q, groups, jpeg), daemon=True).start()

    def _one(self, kind, q, groups, jpeg):
        try:
            z = min(1, 1024 / max(self.size))
            plain = cv2.resize(cv2.imdecode(np.frombuffer(jpeg, np.uint8), 1), None, fx=z, fy=z, interpolation=cv2.INTER_AREA)
            pics = [cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tobytes() for im in (plain, number(plain.copy(), groups, z))]
            about = f"Game: {self.info['description']}\nControls: {self.info['controls']}"
            text = MISSING.format(about=about) if kind == "pointed" else ASK.format(description=self.info["description"], controls=self.info["controls"], numbers=", ".join(map(str, groups)))
            think = kind == "named"
            r = llm.ask([{"role": "user", "content": [llm.image_part(p) for p in pics] + [{"type": "text", "text": text}]}], 1, 6000 if think else 1500, 0, think, timeout=90)[0]
            self.answers.put((kind, q, answer(kind, r["text"], self.size)))
        except Exception:                                        # no answer or a useless one: the tracker goes on by itself
            self.count["failed"] += 1
        finally:
            self.busy.discard(kind)
