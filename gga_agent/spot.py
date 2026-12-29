"""Finds the player by what answers the keys: while two opposite keys are tapped in turn, it alone comes and goes in time with them. Pictures only; knows no game."""
from collections import Counter

import cv2
import numpy as np

OWN = 6_000_000                                                # numbers of the things found by squares
SIDE, SAME, OTHER, LEAST, FARTHEST = 640, 22, 40, 30, 130      # width looked at; colour difference that is none, and that is one; pixels a player has at least; longest step


def small(jpeg):
    im = cv2.imdecode(np.frombuffer(jpeg, np.uint8), 1)
    k = min(1.0, SIDE / im.shape[1])
    return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im


def gap(a, b):
    return cv2.absdiff(a, b).max(axis=2)


def moved(rest, away, axis, sign):
    """(box in the pictures `rest`, way to where it is in the pictures `away`, pixels) of what is here in the ones and there in the others, or None."""
    mask = np.ones(rest[0].shape[:2], bool)
    for some in (rest, away):
        for im in some[1:]:
            mask &= gap(some[0], im) < SAME
    for a in rest:
        for b in away:
            mask &= gap(a, b) > OTHER
    if mask.sum() < 2 * LEAST or mask.mean() > .2:                 # nothing, or the whole view moves
        return None
    best, h, w = None, *mask.shape
    for d in range(3, FARTHEST):
        dx, dy = (sign * d, 0) if axis == 0 else (0, sign * d)
        y0, y1, x0, x1 = max(0, -dy), min(h, h - dy), max(0, -dx), min(w, w - dx)
        here, there = (slice(y0, y1), slice(x0, x1)), (slice(y0 + dy, y1 + dy), slice(x0 + dx, x1 + dx))
        both = mask[here] & mask[there]
        if both.sum() < LEAST or best and both.sum() <= best[0]:
            continue
        fit = (both & (gap(rest[0][here], away[0][there]) < SAME)).astype(np.uint8)
        n, _, stats, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(fit, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
        if n < 2:
            continue
        j = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        x, y, bw, bh, area = map(int, stats[j])
        if area >= LEAST and (best is None or area > best[0]):
            best = area, (x + x0 + bw / 2, y + y0 + bh / 2, bw, bh), (dx, dy)
    return best and (best[1], best[2], best[0])


def answers(pics, axis):
    """What answers two opposite keys, from the pictures before each of the taps a, b, a, b and after the last; a goes left or up.
    ((x, y, w, h) at rest, {0: step of a or None, 1: step of b or None}, pixels) in pixels of the first picture, or None. A wall may stop one of the two."""
    ims = [small(p) for p in pics]
    full = cv2.imdecode(np.frombuffer(pics[0], np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_2).shape[1] * 2
    k = full / ims[0].shape[1]
    out = []
    for rest, away, key, sign in (((0, 2, 4), (1, 3), 0, -1), ((1, 3), (2, 4), 1, 1)):
        got = moved([ims[i] for i in rest], [ims[i] for i in away], axis, sign)
        if got:
            out.append((got[2], tuple(round(v * k, 1) for v in got[0]), {key: tuple(round(v * k, 1) for v in got[1])}))
    if not out:
        return None
    area, box, step = max(out, key=lambda a: a[0])
    return box, step, area


class Squares:
    """The picture cut into squares as big as a step and lined up with the player. What looks alike is the same thing; squares he stood on are floor, those that stopped him wall."""
    CUT, ALIKE, FEW, MOST = 12, 14.0, 4, 160                       # a square is looked at as CUT x CUT colours; mean difference that is none; as many of a look are things, more are ground;
    # more looks than MOST: no picture made of squares

    def __init__(self, step, at, jpeg, width):
        """step: as measured, a few percent off. at: where the player stands. The true size is the one with which the fewest different squares are seen."""
        self.anchor, self.width, self.looks, self.free, self.wall, self.at = at, width, np.zeros((0, self.CUT * self.CUT * 3), np.float32), set(), set(), {}
        self.few, self.scene = set(), 0                                       # goes up when much of the picture changes at once
        self.movers, self.ids = Counter(), {}                      # looks seen to turn up in new places; numbers of the things for the film
        if abs(step[0] - step[1]) < .12 * max(step):
            step = [sum(step) / 2] * 2                             # square ones, most likely
        im = cv2.imdecode(np.frombuffer(jpeg, np.uint8), 1)
        near = max(.06, 3 * self.width / SIDE / min(step))         # the step was measured in a smaller picture: off by up to 3 of its pixels

        def looks(f, ax=0.0, ay=0.0):
            """Different looks per square, so that larger squares, of which there are fewer, are not favoured."""
            self.step, self.anchor = [s * f for s in step], (at[0] + ax * step[0], at[1] + ay * step[1])
            v = self._cut(im)[1]
            return len(set(self._name(v, keep=False))) / len(v), abs(f - 1), abs(ax) + abs(ay), f, ax, ay
        best = min(looks(f) for f in np.arange(1 - near, 1 + near + .001, .01))
        for _ in range(2):                                         # then where they begin, and the size once more
            best = min([best] + [looks(best[3], ax, ay) for ax in (-.1, -.05, 0, .05, .1) for ay in (-.1, -.05, 0, .05, .1)])
            best = min([best] + [looks(best[3] + d, *best[4:]) for d in np.arange(-.0075, .0076, .0025)])
        looks(*best[3:])
        self.different = len(set(self._name(self._cut(im)[1], keep=False)))
        self.good = self.different <= self.MOST

    def cell(self, x, y):
        return round((x - self.anchor[0]) / self.step[0]), round((y - self.anchor[1]) / self.step[1])

    def middle(self, c):
        return self.anchor[0] + c[0] * self.step[0], self.anchor[1] + c[1] * self.step[1]

    def _cut(self, im):
        """[square], their colours. Every square becomes CUT x CUT exactly, so that rounding does not make alike ones differ."""
        k, (h, w) = self.width / im.shape[1], im.shape[:2]
        (sx, sy), (ax, ay), n = (s / k for s in self.step), (a / k for a in self.anchor), self.CUT
        i0, j0, i1, j1 = int(np.ceil(.5 - ax / sx)), int(np.ceil(.5 - ay / sy)), int(np.floor((w - ax) / sx - .5)), int(np.floor((h - ay) / sy - .5))
        cols, rows = i1 - i0 + 1, j1 - j0 + 1
        fx, fy = sx / n, sy / n
        soft = cv2.blur(im, (max(1, round(fx)), max(1, round(fy))))
        m = np.float32([[fx, 0, ax + (i0 - .5) * sx + fx / 2 - .5], [0, fy, ay + (j0 - .5) * sy + fy / 2 - .5]])
        flat = cv2.warpAffine(soft, m, (cols * n, rows * n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        v = flat.reshape(rows, n, cols, n, 3).transpose(0, 2, 1, 3, 4).reshape(rows * cols, -1).astype(np.float32)
        return [(i0 + i, j0 + j) for j in range(rows) for i in range(cols)], v

    def _name(self, v, keep=True):
        """The number of each square's look; new looks get new numbers."""
        looks, out = list(self.looks) if keep else [], np.full(len(v), -1)
        for n, a in enumerate(looks):
            out[(out < 0) & (np.abs(v - a).mean(1) < self.ALIKE)] = n
        while (out < 0).any() and len(looks) < 4 * self.MOST:
            a = v[int(np.argmax(out < 0))]
            out[(out < 0) & (np.abs(v - a).mean(1) < self.ALIKE)] = len(looks)
            looks.append(a)
        if keep:
            self.looks = np.array(looks)
        return out.tolist()

    def see(self, jpeg, me):
        """The squares of a picture; the player's own is left out."""
        where, v = self._cut(cv2.imdecode(np.frombuffer(jpeg, np.uint8), 1))
        if len(set(self._name(v, keep=False))) > self.MOST:        # another screen: none of its looks are kept
            self.at = {}
            return
        now, was = dict(zip(where, self._name(v))), self.at
        if me:
            now.pop(self.cell(*me), None)
        few, new = Counter(now.values()), sum(was.get(c, n) != n for c, n in now.items())
        self.scene += new > .1 * len(now)
        for c, n in now.items() if new <= 4 * self.FEW else ():    # else another scene; it was not here, and the place was in view
            if few[n] <= self.FEW and was.get(c, n) != n and n in was.values():
                self.movers[n] += 1
        self.at, self.few = now, {n for n, k in few.items() if k <= self.FEW}

    def odd(self):
        """[(square, look)] of what is there only a few times and is neither floor nor wall."""
        at = self.at
        count = Counter(at.values())
        if sum(n == 1 for n in count.values()) > self.MOST // 4:   # another screen
            return []
        return [(c, n) for c, n in at.items() if count[n] <= self.FEW and n not in self.free and n not in self.wall]

    def things(self, others):
        """The odd squares that stay where they are and have floor beside them, as objects of the film, but for those the tracker has a box on already."""
        out, (sx, sy) = [], self.step
        for c, n in self.odd():
            x, y = self.middle(c)
            floor = any(self.at.get((c[0] + i, c[1] + j)) in self.free for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if floor and self.movers[n] < 3 and not any(abs(o[2] - x) < .4 * sx and abs(o[3] - y) < .4 * sy and max(o[4:6]) < 2 * max(sx, sy) for o in others):
                out.append([self.ids.setdefault((c, n), OWN + len(self.ids)), f"s{n}", round(x, 1), round(y, 1), round(.8 * sx, 1), round(.8 * sy, 1), 0.0, 0.0])
        return out
