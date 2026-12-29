"""The missed-turn metric on made-up attempts: pytest tests/test_missed_turns.py"""
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "experiments")]
import missed_turns as m                                      # noqa: E402


def attempt(path, t0=0., bad=lambda t: []):
    """path: x at each 1/25 s."""
    return [(t0 + i / 25, dict(on=abs(x) <= 16, x=float(x), y=460., bad=bad(i / 25))) for i, x in enumerate(path)]


def slide(x0, x1, step=10):
    return list(np.arange(x0, x1, step if x1 > x0 else -step))


away = slide(0, 100) + [100] * 5 + slide(100, 0) + [0] * 20                 # back after 0.5 s
stuck = slide(0, 200) + [200] * 40                                          # never back
left = [-x for x in away]


def test_back_cues():
    runs = m.attempts(attempt(away) + [(9, None)] + attempt(stuck, 10) + [(19, None)] + attempt(left, 20) + [(29, None)] + attempt([0] * 60, 30))
    c = m.cues(runs)
    assert [(x["run"], x["ok"], x["need"]) for x in c] == [(0, True, {"Left"}), (1, False, {"Left"}), (2, True, {"Right"})], c
    assert [x["ok"] for x in m.cues(runs, .3)] == [False, False, False]


def test_dodge_cues():
    square = lambda t: [(5., 200. + m.FALL * t, 20, 20)]                        # falls on the line, reaches the player after about 1 s
    for path, ok in (([0] * 60, False), ([0] * 10 + slide(0, 60) + [60] * 44, True)):
        d = [x for x in m.cues(m.attempts(attempt(path, bad=square))) if x["kind"] == "dodge"]
        assert [x["ok"] for x in d] == [ok], d
    assert not [x for x in m.cues(m.attempts(attempt([0] * 60, bad=lambda t: [(90., 200. + m.FALL * t, 20, 20)]))) if x["kind"] == "dodge"]


def test_causes():
    miss = m.cues(m.attempts(attempt(stuck, 10)))[0]
    for said, why in (([(0, .2, "Left")], "right key in time, no turn"), ([(.5, .3, "Left")], m.SLOW[0]), ([(.1, 4., "Space")], m.SLOW[1]), ([], m.SLOW[1]),
                      ([(.1, .2, "Right"), (.3, .2, "mouse")], "wrong direction"), ([(.1, .2, "mouse")], "mouse"), ([(.1, .2, "Space")], "Space"), ([(.1, .2, "Up")], "other key")):
        assert m.cause(miss, [(a + miss["t"] - 7, b, k) for a, b, k in said], 7) == why, (said, why)


def test_log_and_clocks():
    line = "[off_line t=  4.2] infer #11 0.22s ok  '%s'\n"
    text = "".join(line % s for s in ('{"tool": "move", "params": {"x": 5, "y": 8}}', '{"tool": "press_key", "params": {"key": "Space"}}', '{"tool": "wait", "params": {}}',
                                      '{"tool": "sequence", "params": {"steps": [{"keys": ["ArrowLeft"]}]}}', '{"tool": "hold_ke'))
    assert [k for *_, k in m.answers(text)] == ["mouse", "Space", "waited", "Left"]
    rng = np.random.default_rng(1)
    begins = np.cumsum(rng.uniform(3, 7, 12))
    many = m.attempts([f for b in begins for f in attempt([0] * 12 + slide(0, 60) + [60] * 9, b) + [(b + 2, None)]])
    shift, _ = m.align(many, [(b - 12.3 - .3, .2, "Space") for b in begins] + [(b + .4 - 12.3 - .2, .1, "Right") for b in begins])
    assert abs(shift - 12.3) < .25, shift


def test_picture():
    import cv2
    p = np.full((512, 512, 3), (171, 222, 255), np.uint8)
    p[:, 254:258] = (50, 205, 154)
    p[448:480, 264:296], p[456:480, 264:296] = 0, (255, 144, 30)
    cv2.rectangle(p, (300, 100), (319, 125), (0, 165, 255), -1)
    f = m.look(p)
    assert f["on"] and abs(f["x"] - 24) < 2 and abs(f["y"] - 464) < 2 and [tuple(np.round(b)) for b in f["bad"]] == [(54, 113, 20, 26)], f
