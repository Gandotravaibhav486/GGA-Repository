"""The player found by its colours, on made-up pictures: python gga_agent/tests/colours.py"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
import cv2                                          # noqa: E402
import numpy as np                                  # noqa: E402
from gga_agent.colours import Colours               # noqa: E402

rng = np.random.default_rng(0)
SPACE = np.clip(rng.normal(45, 3, (450, 800, 3)), 0, 255).astype(np.uint8)


def scene(ship, turn=0, rocks=((100, 100), (600, 300), (300, 380))):
    """A green and white ship at a place and angle, or none; grey rocks; and its small copies that count the lives."""
    im = SPACE.copy()
    for x, y in rocks:
        cv2.circle(im, (x, y), 20, (150, 160, 150), -1)
    def draw(x, y, r, t):
        p = [(x + r * np.cos(t + a) * f, y + r * np.sin(t + a) * f) for a, f in ((0, 1), (2.4, 1), (np.pi, .4), (-2.4, 1))]
        cv2.fillPoly(im, [np.int32(p)], (240, 245, 240))
        cv2.circle(im, (int(x), int(y)), max(2, r // 3), (40, 200, 90), -1)
    for i in range(3):
        draw(15 + 18 * i, 12, 6, 0)
    if ship:
        draw(*ship, 18, turn)
    return im


c = Colours()
c.learn(scene((400, 200)), 400, 200, 36, 36)
assert not c.sure                                   # one answer is not enough
c.learn(scene((420, 200), 1), 420, 200, 36, 36)
assert c.sure
for turn in np.linspace(0, 6, 13):                  # any angle, anywhere
    x, y, *_ = c.find(scene((700, 60), turn))
    assert np.hypot(x - 700, y - 60) < 8, (turn, x, y)
assert c.find(scene(None)) is None                  # neither a rock nor the lives counter
assert c.unlike(scene(None), 600, 300) and not c.unlike(scene((500, 100)), 500, 100)
c.learn(scene((400, 200)), 600, 300, 40, 40)        # one wrong answer: a rock
assert c.sure and np.hypot(*(np.array(c.find(scene((200, 250), 2))[:2]) - (200, 250))) < 8
one = Colours()                                     # one right and one wrong answer: no majority, not used
one.learn(scene((400, 200)), 400, 200, 36, 36)
one.learn(cv2.circle(scene((400, 200)), (250, 60), 15, (30, 90, 240), -1), 250, 60, 30, 30)
assert not one.sure
twin = Colours()                                    # a player with a twin cannot be told by its colours
for _ in range(3):
    im = scene((400, 200))
    im[230:270, 580:620] = im[180:220, 380:420]
    twin.learn(im, 400, 200, 36, 36)
assert not twin.sure
print("ok")
