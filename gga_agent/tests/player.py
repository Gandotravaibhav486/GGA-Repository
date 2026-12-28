"""The player finder on a made-up film, no model: python gga_agent/tests/player.py HOST_PROJECT

A figure steps from square to square when an arrow key is pressed. Once it was named it must keep one id through its steps, sit where the figure is, and be the only thing with that id."""
import sys
from pathlib import Path

HOST = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[2])]
import cv2
import numpy as np
from gga_agent.parliament import steered
from gga_agent.player import Player

W, H, TILE = 640, 480, 40
rng = np.random.default_rng(0)
FLOOR = np.full((H, W, 3), (60, 35, 10), np.uint8)
for x, y in rng.integers(0, (W - 6, H - 6), (150, 2)):
    cv2.rectangle(FLOOR, (int(x), int(y)), (int(x) + 3, int(y) + 3), (70, 120, 60), -1)


def scene(x, y):
    im = FLOOR.copy()
    cv2.rectangle(im, (x - 16, y - 16), (x + 15, y + 15), (80, 220, 250), -1)
    cv2.rectangle(im, (x - 10, y - 10), (x + 9, y + 2), (60, 30, 20), -1)
    cv2.circle(im, (x - 4, y - 5), 2, (80, 220, 250), -1)
    return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tobytes()


p, x, y, film, asked = Player(W, H), 300, 220, [], None
WAYS = dict(ArrowLeft=(-1, 0), ArrowRight=(1, 0), ArrowUp=(0, -1), ArrowDown=(0, 1))
for f in range(400):
    press = f > 80 and f % 15 == 0
    k = list(WAYS)[rng.integers(4)] if press else None
    if k and TILE < x + TILE * WAYS[k][0] < W - TILE and TILE < y + TILE * WAYS[k][1] < H - TILE:
        x, y = x + TILE * WAYS[k][0], y + TILE * WAYS[k][1]
    if f == 60:
        me = min((a for a in p.base.tracks if not a.missed), key=lambda a: np.hypot(a.x - x, a.y - y))
        p.named(asked, me.kind, {me.kind: "player"}, quick=True)
    p.update(f, scene(x, y), (k,) if k else (), None)
    if f == 40:
        asked = p.question()
    if f > 60:
        assert p.player is not None, f"lost at {f}"
        film.append((p.player.id, np.hypot(p.player.x - x, p.player.y - y)))
        assert sum(t.id == p.player.id for t in p.tracks) == 1
right = np.mean([d < 12 for _, d in film])
print(f"on the figure in {right:.0%} of frames, {len({i for i, _ in film})} identities")
assert right > .95 and len({i for i, _ in film}) == 1

MOUSE, KEYS = dict(controls="Left-click a block to dig it."), dict(controls="Use the arrow keys to move.")
at = lambda i, moving: dict(o=[[1, "k1", 5.0 * i * moving, 0, 9, 9, 0, 0]], me=1)
assert steered([at(i, 1) for i in range(100)], MOUSE)[50]["me"] == 1 and steered([at(i, 0) for i in range(100)], MOUSE)[50]["me"] is None
assert steered([at(i, 0) for i in range(100)], KEYS)[50]["me"] == 1            # keys alone: the player must still be seen moving
print("ok")
