"""The screenshot the backup player gets, with a box and a name on what matters: YOU, enemy, hazard, pickup, goal, projectile. Places come from the tracker, names from the model's
own answers about the tracker's boxes (gga_agent/player.py); no question is added. Background, letters, ground and pieces of a board get none: naming them says nothing and hides the
picture. A picture the tracker has not looked at in time, or with nothing named in it, goes out as it is. Knows no game."""
import io
import math
import os
import threading
from collections import Counter, deque

import cv2
import numpy as np
from PIL import Image

from gga_agent.player import Player
from gga_agent.rulelog import TEXT

SIDE, BOXES, NAMES, BIG, AGREE, SEEN = 768, 12, 4, .1, .7, 8.0   # longest side, as the player gets it; boxes and written names per role; share of the screen from which a box is no thing; share of answers
                                                       # that must agree; spread of colour below which a place is empty
SAME = dict(hazard="bad", enemy="bad", pickup="good", goal="good")       # answers that do not contradict each other
COLOURS = dict(YOU=(90, 255, 90), enemy=(70, 70, 255), hazard=(40, 150, 255), pickup=(50, 235, 255), goal=(255, 200, 60), helper=(255, 255, 120), projectile=(255, 120, 255))      # BGR
BEHIND = 2                                             # frames the tracker may be behind the picture; its boxes are then moved on by their speed
KEEP = os.environ.get("PARLIAMENT_LABELS_DIR")       # a record: one in 40 of the pictures sent goes there; none when PARLIAMENT_RULES_TEXT=0
TOLD = "The coloured boxes and names in the picture are not part of the game: a program drew them on what it follows{you}. They can be wrong or missing; trust what you see."


class Naming(Player):
    """The player finder, which also keeps what the model called each box and each look. One answer is often wrong: a look needs several that agree before others like it get its name."""

    def __init__(self, width, height):
        super().__init__(width, height)
        self.said, self.agree, self.marks = {}, deque(maxlen=4), {}       # {track id or ("look", kind): [role, ...]}; whether the last answers meant what is followed; {frame: things}
        self.speeds = {}                                       # {frame: [(vx, vy) of each of its things]}

    def question(self):
        a = self.player
        return dict(super().question(), you=(a.x, a.y, max(a.w, a.h)) if a is not None else None)

    def _say(self, key, role):
        self.said.setdefault(key, deque(maxlen=6)).append(role)

    def named(self, q, player, roles, quick=False):
        super().named(q, player, roles, quick)
        for g, r in roles.items():
            if g in q["ids"] and isinstance(r, str):
                self._say(("look", g), r)
                for i in q["ids"][g]:
                    self._say(i, r)
        if player in q["ids"] and q["you"]:
            x, y, size = q["you"]
            self.agree.append(any(i in q["at"] and math.hypot(q["at"][i][0] - x, q["at"][i][1] - y) <= .6 * size for i in q["ids"][player]))

    def pointed(self, q, points):
        super().pointed(q, points)
        for x, y, r in points:                                 # "has no box of its own" is often said of what has one
            near = [(math.hypot(a[0] - x, a[1] - y), i) for i, a in q["at"].items() if abs(a[0] - x) <= .6 * a[2] and abs(a[1] - y) <= .6 * a[3] and a[2] * a[3] < .02 * self.w * self.h]
            if near:
                self._say(min(near)[1], r)
                kind = next((k for k, ids in q["ids"].items() if min(near)[1] in ids), None)
                if kind is not None:
                    self._say(("look", kind), r)

    def role(self, a):
        """What a box is called: by the answers about this very box, else by those about its look; None when they do not agree."""
        own, look = self.said.get(a.id, ()), self.said.get(("look", a.kind), ())
        for said, least in ((own, 2), (look, 2)):
            if len(said) >= least:
                r, n = Counter(SAME.get(r, r) for r in said).most_common(1)[0]
                if n >= AGREE * len(said) and n >= least:
                    return next(s for s in reversed(said) if SAME.get(s, s) == r)
                return None
        return None

    def _there(self, a):
        """Something can be seen there: the tracker may hold on to a patch of empty background."""
        k, (h, w) = self.k, self.im.shape[:2]
        x0, x1, y0, y1 = (a.x - .65 * a.w) / k - 1, (a.x + .65 * a.w) / k + 2, (a.y - .65 * a.h) / k - 1, (a.y + .65 * a.h) / k + 2
        part = self.im[max(0, int(y0)):min(h, int(y1)), max(0, int(x0)):min(w, int(x1))]
        return part.size > 0 and float(part.std(axis=(0, 1)).max()) > SEEN

    def _output(self):
        super()._output()
        out, big, speed = [], BIG * self.w * self.h, {}
        for a in self.tracks:
            if a is not self.player and not a.missed and a.age >= 3 and a.w * a.h <= big and 0 <= a.x < self.w and 0 <= a.y < self.h and (r := self.role(a)) in COLOURS and self._there(a):
                out.append((r, [a.x, a.y, a.w, a.h]))
                speed[id(out[-1][1])] = a.vx, a.vy
        a, me = self.player, []
        if a is not None and not a.missed and a.w * a.h <= big and len(self.agree) >= 2 and sum(self.agree) >= AGREE * len(self.agree):
            me = [("YOU", [a.x, a.y, a.w, a.h])]
            speed[id(me[0][1])] = a.vx, a.vy
            out = [(r, b) for r, b in out if abs(b[0] - a.x) > .3 * max(a.w, b[2]) or abs(b[1] - a.y) > .3 * max(a.h, b[3])]       # its own box may lie around it
        things = [p for r in COLOURS for p in [q for q in out if q[0] == r][:BOXES]] + me
        self.speeds[self.frame] = [speed[id(b)] for _, b in things]
        self.marks[self.frame] = things                          # last: another thread reads them
        self.marks.pop(self.frame - 60, None), self.speeds.pop(self.frame - 60, None)

    def newest(self, frame):
        """(things, frames behind) for a picture the tracker may not have reached yet, or (None, 0) when it is too far behind."""
        for n in range(BEHIND + 1):
            if (things := self.marks.get(frame - n)) is not None:
                if n:
                    things = [(r, [x + n * vx, y + n * vy, w, h]) for (r, (x, y, w, h)), (vx, vy) in zip(things, self.speeds.get(frame - n, ()))]
                    things = [(r, b) for r, b in things if 0 <= b[0] < self.w and 0 <= b[1] < self.h]
                return things, n
        return None, 0


def draw(jpeg, size, things):
    im = cv2.imdecode(np.frombuffer(jpeg, np.uint8), 1)
    k = min(1.0, SIDE / max(size))
    im = cv2.resize(im, (round(size[0] * k), round(size[1] * k)), interpolation=cv2.INTER_AREA)
    texts, count = [], {}
    for name, (x, y, w, h) in things:
        a, b = (round((x - w / 2) * k) - 2, round((y - h / 2) * k) - 2), (round((x + w / 2) * k) + 2, round((y + h / 2) * k) + 2)
        cv2.rectangle(im, a, b, COLOURS[name], 2 if name == "YOU" else 1)
        count[name] = count.get(name, 0) + 1
        if count[name] <= NAMES:
            texts.append((name, a, b))
    for name, a, b in texts:                                   # last, so that no box crosses a name
        (w, h), _ = cv2.getTextSize(name, 0, .4, 1)
        x, y = min(max(0, a[0]), im.shape[1] - w - 2), a[1] - 2 if a[1] > h + 4 else min(im.shape[0] - 2, b[1] + h + 3)
        cv2.rectangle(im, (x, y - h - 1), (x + w + 1, y + 2), (0, 0, 0), -1)
        cv2.putText(im, name, (x + 1, y), 0, .4, COLOURS[name], 1, cv2.LINE_AA)
    return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes()


def small(jpeg):
    """The player's own way to tell whether the screen has changed (the host's baseline)."""
    return Image.open(io.BytesIO(jpeg)).convert("RGB").convert("L").resize((64, 64))


class Labels:
    def __init__(self):
        self.lock, self.count = threading.Lock(), dict(labelled=0, nothing=0, late=0, errors=0, you=0, things=0, moved=0)
        self.why = None

    def add(self, **n):
        with self.lock:
            for k, v in n.items():
                self.count[k] += v

    def picture(self, jpeg, things, size, behind=0):
        """(picture, what to tell about it), or None when there is nothing to mark. things: of this very picture, None when the tracker is late."""
        if things is None:
            self.add(late=1)
            return None
        if not things:
            self.add(nothing=1)
            return None
        you = things[-1][0] == "YOU"
        self.add(labelled=1, you=you, things=len(things) - you, moved=behind > 0)
        pic = draw(jpeg, size, things)
        if KEEP and TEXT and self.count["labelled"] % 40 == 1:
            os.makedirs(KEEP, exist_ok=True)
            with open(os.path.join(KEEP, f"{self.count['labelled']:04}.jpg"), "wb") as f:
                f.write(pic)
        return pic, TOLD.format(you="; YOU is what you control" if you else "")

    def summary(self):
        with self.lock:
            return dict(self.count, why=self.why)
