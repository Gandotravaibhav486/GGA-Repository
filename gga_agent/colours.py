"""Finds the player by the colours that set it apart from the rest of the screen.

A picture of the player fits only while it keeps its pose; a ship that turns, crosses the edge of the screen or comes back after a crash is lost by it, and the
tracker settles on something else. Colours stay. From the frames in which the vision model named the player: which colours are dense in its box and rare elsewhere.
Every pixel of a frame then gets the weight of its colour, and the place where the most weight comes together is the player.
Used only when the player stands out this way in at least VOTES of the frames in which it was named; one wrong answer is not enough."""
import cv2
import numpy as np

VOTES, STRONG, KEPT, SAME = 2, 4, 6, .5        # answers that must agree; answers remembered; overlap of colours that counts as agreeing
LEAST, MOST, NEXT = .45, 2.2, .7    # weight found, as a share of what the player had when named; the next best place must have less than this share of it


def codes(im):
    c = (im >> 4).astype(np.uint16)
    return (c[..., 0] << 8) | (c[..., 1] << 4) | c[..., 2]


class Colours:
    def __init__(self):
        self.votes = []             # (box histogram, frame histogram, (w, h)) per answer, newest last
        self.proofs = []            # the same, from what answers the keys: believed until STRONG later answers agree on something else
        self.table = None           # weight of each colour, when sure
        self.size, self.full, self.found = None, 0, 0       # found: frames in which the player was seen by these colours

    @property
    def sure(self):
        return self.table is not None

    @staticmethod
    def _weights(inside, outside):
        """0 for colours as common elsewhere as in the box, up to 1 for those only it has. Densities, so a big screen does not outvote a small player."""
        a, b = inside / max(inside.sum(), 1), outside / max(outside.sum(), 1)
        return np.clip(2 * a / (a + 8 * b + 1e-4) - 1, 0, 1).astype(np.float32)

    def learn(self, im, x, y, w, h, proof=False):
        """proof: the place is known from what answers the keys, not from an answer of the model."""
        H, W = im.shape[:2]
        x0, y0, x1, y1 = max(0, round(x - w / 2)), max(0, round(y - h / 2)), min(W, round(x + w / 2)), min(H, round(y + h / 2))
        if min(x1 - x0, y1 - y0) < 5 or max(x1 - x0, y1 - y0) > .2 * max(H, W):
            return
        c = codes(im)
        inside = np.bincount(c[y0:y1, x0:x1].ravel(), minlength=4096).astype(float)
        outside = np.bincount(c.ravel(), minlength=4096) - inside
        table, size = self._weights(inside, outside), (x1 - x0, y1 - y0)
        there = self._best(table[c], size)
        full = float(table[c[y0:y1, x0:x1]].sum())
        good = full >= 12 and np.hypot(there[0] - x, there[1] - y) <= .6 * max(size) and there[3] < NEXT * there[2]
        vote = inside, outside, size, table, good
        if proof:
            self.proofs = [*self.proofs, vote] if good else self.proofs
        else:
            self.votes = (self.votes + [vote])[-KEPT:]
        self._count()

    def _count(self):
        """The largest group of answers that agree; it must be more than half of them."""
        best = []
        for v in self.votes[::-1]:
            if v[4]:
                like = [u for u in self.votes if u[4] and self._alike(u, v)]
                best = like if len(like) > len(best) else best
        if self.proofs:
            if len(best) >= STRONG and not any(self._alike(p, best[0]) for p in self.proofs):
                self.proofs = []
            else:
                best = self.proofs + [u for u in self.votes if u[4] and self._alike(u, self.proofs[-1])]
        if not self.proofs and (len(best) < VOTES or 2 * len(best) <= len(self.votes)):
            self.table, self.found = None, 0
            return
        inside, outside = sum(v[0] / v[0].sum() for v in best), sum(v[1] / v[1].sum() for v in best)
        self.table = self._weights(inside, outside)
        self.size = tuple(np.median([v[2] for v in best], 0))
        self.full = float(np.median([(self.table * v[0]).sum() for v in best]))

    @staticmethod
    def _alike(u, v):
        a, b = u[0] * u[3], v[0] * v[3]
        return np.minimum(a / max(a.sum(), 1e-9), b / max(b.sum(), 1e-9)).sum() >= SAME and .5 < max(u[2]) / max(v[2]) < 2

    @staticmethod
    def _best(m, size):
        """(x, y, weight there, weight at the next best place) for a window a little larger than the player."""
        s = max(5, round(1.1 * max(size)))
        d = cv2.boxFilter(m, cv2.CV_32F, (s, s), normalize=False, borderType=cv2.BORDER_CONSTANT)
        _, top, _, (x, y) = cv2.minMaxLoc(d)
        d[max(0, y - s):y + s + 1, max(0, x - s):x + s + 1] = 0
        x0, y0 = max(0, x - s // 2), max(0, y - s // 2)
        part = m[y0:y + s // 2 + 1, x0:x + s // 2 + 1]
        n = float(part.sum())
        if n > 0:                   # its middle, not that of the window
            x, y = x0 + float(part.sum(0) @ np.arange(part.shape[1])) / n, y0 + float(part.sum(1) @ np.arange(part.shape[0])) / n
        return x, y, top, float(d.max())

    def find(self, im):
        """(x, y, w, h) of the player in the picture, or None."""
        x, y, n, other = self._best(self.table[codes(im)], self.size)
        if not (LEAST * self.full <= n <= MOST * self.full and other < NEXT * n):
            return None
        self.found += 1
        return (x, y, *self.size)

    def unlike(self, im, x, y):
        """Whether what is at a place clearly has other colours than the player."""
        r = .6 * max(self.size)
        part = im[max(0, round(y - r)):max(0, round(y + r)), max(0, round(x - r)):max(0, round(x + r))]
        return part.size == 0 or float(self.table[codes(part)].sum()) < .5 * LEAST * self.full
