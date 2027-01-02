"""Names on the player's picture: when a box gets one, what the model is sent, and that nothing else changes. No model: python gga_agent/tests/labels.py HOST_PROJECT"""
import io
import os
import sys
from pathlib import Path
from types import SimpleNamespace as NS

os.environ.update(PARLIAMENT_LABELS="1")
HOST = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[2])]
import cv2                                                 # noqa: E402
import numpy as np                                         # noqa: E402
from PIL import Image                                      # noqa: E402
from gga_agent import agent                                # noqa: E402
from gga_agent.labels import Labels, Naming                # noqa: E402

W, H = 640, 480


def scene(f):
    """A figure going right, a red ball falling, and a fixed yellow square."""
    im = np.full((H, W, 3), (60, 35, 10), np.uint8)
    me, ball = (100 + 2 * f, 400), (400, 40 + 2 * f)
    cv2.rectangle(im, (me[0] - 15, 385), (me[0] + 15, 415), (80, 220, 90), -1)
    cv2.circle(im, ball, 14, (60, 60, 240), -1)
    cv2.rectangle(im, (540, 100), (570, 130), (60, 230, 240), -1)
    return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tobytes(), dict(me=me, ball=ball, box=(555, 115))


def film(answers, last=150):
    """answers: [(asked at, {thing: role}, named player or None)], each arriving 10 frames later"""
    p, asked = Naming(W, H), {}
    for f in range(last):
        for at, roles, who in answers:
            if f == at + 10:
                q, true = asked[at]
                kind = {n: next(k for k, ids in q["ids"].items() for i in ids if i in q["at"] and np.hypot(q["at"][i][0] - x, q["at"][i][1] - y) < 12) for n, (x, y) in true.items()}
                p.named(q, kind.get(who), {kind[n]: r for n, r in roles.items()}, quick=True)
        jpeg, true = scene(f)
        p.update(f, jpeg, (), None)
        if f in [a[0] for a in answers]:
            asked[f] = p.question(), true
    return p, jpeg, true


ROLES = dict(me="player", ball="hazard", box="pickup")
one, *_ = film([(40, ROLES, "me")])
assert not one.marks[149], one.marks[149]
print("one answer is not enough for a name")

three = [(40 + 20 * i, ROLES, "me") for i in range(4)]
p, jpeg, true = film(three)
got = dict(p.marks[149])
assert set(got) == {"YOU", "hazard", "pickup"} and all(np.hypot(got[n][0] - true[t][0], got[n][1] - true[t][1]) < 6 for n, t in (("YOU", "me"), ("hazard", "ball"), ("pickup", "box"))), (got, true)
print("after answers that agree each thing has its name, where it is")

assert p.newest(149) == (p.marks[149], 0) and p.newest(152) == (None, 0)
late, behind = p.newest(151)
true = scene(151)[1]
assert behind == 2 and all(np.hypot(dict(late)[n][0] - true[t][0], dict(late)[n][1] - true[t][1]) < 3 for n, t in (("YOU", "me"), ("hazard", "ball"), ("pickup", "box"))), (late, true)
assert p.marks[149][0][1] == got[p.marks[149][0][0]]             # what was kept is not changed by it
print("up to two frames late, the boxes are moved on to where the things are by now; later than that there are none")

p, *_ = film([(at, dict(r, ball=("hazard", "pickup")[i % 2], box="text"), w) for i, (at, r, w) in enumerate(three)])
assert set(dict(p.marks[149])) == {"YOU"}, p.marks[149]
print("answers that contradict each other, and letters, give no name")

# what the model is sent
marks, sent = Labels(), []
agent.live.baseline.llm.chat = lambda messages, tokens: (sent.append(messages), '{"tool":"press_key","params":{"key":"Space"}}')[1]
things = [("hazard", got["hazard"]), ("YOU", got["YOU"])]
base, info = agent.Told(), dict(description="Eat dots.", controls="Arrow keys.", remaining_s=500, width=W, height=H)


def think(label, picture=jpeg):
    base.label = label
    base._think(picture, info, 7.45, base.game)
    user = sent[-1][1]["content"]
    import base64
    return Image.open(io.BytesIO(base64.b64decode(user[0]["image_url"]["url"].split(",", 1)[1]))), user[1]["text"]


plain, text = think(lambda j, at: None)
assert "program" not in text and "has not changed" not in text
named, told = think(lambda j, at: marks.picture(j, things, (W, H)))
assert "YOU is what you control" in told and "has not changed" in told and np.abs(np.asarray(named, int) - np.asarray(plain, int)).max() > 100, told       # the same screen, though boxes came
same, told = think(lambda j, at: marks.picture(j, [], (W, H)))
assert "program" not in told and "has not changed" in told and np.abs(np.asarray(same, int) - np.asarray(plain, int)).max() < 3
_, told = think(lambda j, at: marks.picture(j, things, (W, H)), scene(60)[0])
assert "has not changed" not in told
assert marks.picture(jpeg, None, (W, H)) is None and marks.summary() == dict(labelled=2, nothing=1, late=1, errors=0, you=2, things=2, moved=0, why=None), marks.summary()
print("boxes and one line about them are sent when there is something to name, else the picture as it was; a screen that stands still is still noticed")
print("ok")
