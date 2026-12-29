"""How many sideways turns an agent misses in Off Line, and why: python experiments/missed_turns.py VIDEO [--log KAGGLE_LOG] [--window 0.6]

VIDEO is the harness's 640x640 recording. For measuring only: it knows this game's colours, and no agent uses it.
  back cue   the player is off the line; it must be moving back within the window
  dodge cue  an orange square falls straight at the player and is 0.5 to 1 s away; the player must be out of its path when it arrives
Missed-turn rate = missed cues / all cues. With the log of the notebook that made the video (lines "[off_line t= 4.2] infer #11 0.22s ok '{...}'"),
every miss gets a cause. The log holds the model's answers only: keys pressed by other parts of the agent are not seen."""
import argparse
import json
import re
from collections import Counter

import numpy as np

LINE, HALF, FALL = 256, 16, 240            # the line's place, half the player's width, speed of falling squares: pixels of the 512-pixel game, seconds
SLOW = ("right key, too late", "no answer in time")


def look(p):
    """One 512x512 BGR picture of the game -> None on the title screen, else the line's state, the player's middle and the orange squares."""
    import cv2
    near = lambda bgr, d: np.abs(p.astype(np.int16) - np.int16(bgr)).max(2) < d
    if near((255, 144, 30), 45)[:110].sum() > 4000:
        return None
    b, g, r = p[60:452, 253:259].reshape(-1, 3).astype(int).T
    on = ((g > b + 60) & (g > r + 20)).mean() > ((b > g + 60) & (b > r + 40)).mean()
    box = lambda m, close, size: cv2.connectedComponentsWithStats(cv2.morphologyEx(cv2.copyMakeBorder(
        cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((close, close), np.uint8)), 20, 20, 20, 20, cv2.BORDER_CONSTANT),
        cv2.MORPH_OPEN, np.ones(size, np.uint8)))[2][1:] - [20, 20, 0, 0, 0]
    me = [s for s in box((p.max(2) < 60) | near((205, 90, 106), 35) | near((255, 144, 30), 35), 7, (17, 15)) if s[4] > 260 and max(s[2], s[3]) < 48]
    x, y, w, h, _ = max(me, key=lambda s: s[4]) if me else (np.nan,) * 5
    return dict(on=bool(on), x=x + w / 2 - LINE, y=y + h / 2, bad=[(a + c / 2 - LINE, d + e / 2, c, e) for a, d, c, e, _ in box(near((0, 165, 255), 45), 1, (11, 11))])


def attempts(frames):
    """[(time, look)] -> attempts between title screens. Where the player is not seen, or its place disagrees with the line's colour, it is filled in."""
    out, cur = [], []
    for t, f in [*frames, (0, None)]:
        if f is not None:
            cur.append(dict(f, t=t))
            continue
        good = [k for k, r in enumerate(cur) if r["x"] == r["x"] and (abs(r["x"]) <= HALF) == r["on"]]
        if len(cur) > 10 and good:
            for key in "xy":
                for r, v in zip(cur, np.interp(range(len(cur)), good, [cur[k][key] for k in good])):
                    r[key] = v
            out.append(cur)
        cur = []
    return out


def cues(runs, window=.6):
    out = []
    for n, u in enumerate(runs):
        t, on, k = [r["t"] for r in u], [r["on"] for r in u], 0
        back = lambda j, side: (u[j]["x"] - u[min(len(u) - 1, j + 3)]["x"]) * side > 12
        while k < len(u):
            if on[k]:
                k += 1
                continue
            side, j = np.sign(u[k]["x"]) or 1, k
            while j < len(u) and not on[j] and not back(j, side):
                j += 1
            took = t[j] - t[k] if j < len(u) else None
            if took is not None and took < .08 and k and not on[k - 1]:             # still on the same way back
                k = j + 1
                continue
            ok = took is not None and took <= window
            if ok or t[-1] - t[k] >= window:                                        # an attempt that ends sooner decides nothing
                out.append(dict(kind="back", run=n, t=t[k], end=t[k] + window, need={"Left" if side > 0 else "Right"}, ok=ok, took=took, start=t[k] - t[0] < .15))
            while j < len(u) and not on[j] and back(j, side):
                j += 1
            k = max(j, k + 1)
        free = -1
        for r in u:
            for x, y, w, h in r["bad"] if r["t"] >= free else ():
                gap = r["y"] - HALF - (y + h / 2)
                if abs(x - r["x"]) < HALF + w / 2 and .5 * FALL < gap <= FALL:
                    j = int(np.searchsorted(t, r["t"] + gap / FALL))
                    if j < len(u):
                        out.append(dict(kind="dodge", run=n, t=r["t"], end=t[j], need={"Left", "Right"}, ok=bool(abs(x - u[j]["x"]) >= HALF + w / 2), took=None, start=False))
                        free = t[j]
                    break
    return out


def answers(text, game="off_line"):
    """The model's answers: (time of the picture, seconds it took, Left/Right/Up/Down/Space/mouse/waited/other key)."""
    try:
        text = "".join(x.get("data", "") for x in json.loads(text))               # Kaggle's own form of a log
    except ValueError:
        pass
    out = []
    for m in re.finditer(rf"\[{game} t=\s*([\d.]+)\] infer #\d+ ([\d.]+)s \w+\s+'(.*)'", text):
        try:
            a = json.loads(m[3])
            p = a.get("params") or {}
        except ValueError:
            continue
        keys = [p.get("key")] if a["tool"] == "press_key" else p.get("keys", []) + [k for s in p.get("steps", []) for k in s.get("keys", [])]
        out.append((float(m[1]), float(m[2]), "mouse" if a["tool"] in ("move", "click", "drag") else str(keys[0]).replace("Arrow", "") if keys else "waited"))
    return out


def align(runs, said, most=60):
    """Seconds from the log's clock to the video's: attempts start just after a Space, slides just after an arrow. Returns it and how many of each fit."""
    starts = [u[0]["t"] for u in runs]
    slides = [(u[k]["t"], np.sign(u[k + 1]["x"] - u[k - 1]["x"])) for u in runs for k in range(3, len(u) - 1)
              if abs(u[k - 1]["x"] - u[k - 3]["x"]) < 1.5 and abs(u[k + 1]["x"] - u[k - 1]["x"]) > 6]
    space, side = [a + b for a, b, k in said if k == "Space"], [(a + b, 1 if k == "Right" else -1) for a, b, k in said if k in ("Left", "Right")]
    fit = lambda o: (sum(any(0 <= s - a - o < .35 for a in space) for s in starts), sum(any(0 <= s - a - o < .35 and w == v for s, w in slides) for a, v in side))
    grid = [round(o, 2) for o in np.arange(-5, most, .05)]
    fits = {o: fit(o) for o in grid}
    best = max(grid, key=lambda o: fits[o][0] / max(len(starts), 1) + fits[o][1] / max(len(side), 1))
    return best, f"{fits[best][0]} of {len(starts)} attempts, {fits[best][1]} of {len(side)} arrow answers"


def cause(cue, said, shift):
    """Why a cue was missed, from the answers to pictures taken between the cue and its deadline."""
    seen = [(a + shift, a + shift + b, k) for a, b, k in said if cue["t"] <= a + shift < cue["end"]]
    done = [k for _, end, k in seen if end <= cue["end"]]
    if cue["need"] & {k for *_, k in seen}:
        return "right key in time, no turn" if cue["need"] & set(done) else SLOW[0]
    if not done:
        return SLOW[1]
    if {"Left", "Right"} & {k for *_, k in seen}:
        return "wrong direction"
    k = Counter(k for *_, k in seen).most_common(1)[0][0]
    return dict(Space="Space", mouse="mouse", waited="waited").get(k, "other key")


def read(video):
    import cv2
    film, out = cv2.VideoCapture(str(video)), []
    while True:
        ok, f = film.read()
        if not ok:
            return out
        if f.shape[:2] != (640, 640):
            raise SystemExit(f"expected a 640x640 video, got {f.shape[1]}x{f.shape[0]}")
        out.append((film.get(cv2.CAP_PROP_POS_MSEC) / 1000, look(f[64:576, 64:576])))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video"), p.add_argument("--log"), p.add_argument("--window", type=float, default=.6)
    a = p.parse_args()
    runs = attempts(read(a.video))
    said = answers(open(a.log).read()) if a.log else []
    if said:
        shift, fit = align(runs, said)
        print(f"log + {shift:.2f} s = video ({fit})\n")
    print("| Window | Missed | Back to the line | Dodge | Attempts that start off the line |" + (" Too slow |" if said else "") + "\n" + "|---" * (6 if said else 5) + "|")
    for w in sorted({.4, a.window, 1.}):
        c = cues(runs, w)
        of = lambda s: f"{sum(not x['ok'] for x in s)} of {len(s)}"
        why = Counter(cause(x, said, shift) for x in c if not x["ok"]) if said else {}
        print(f"| {w} s | {of(c)} | {of([x for x in c if x['kind'] == 'back'])} | {of([x for x in c if x['kind'] == 'dodge'])} | {of([x for x in c if x['start']])} |"
              + (f" {sum(why[k] for k in SLOW)} |" if said else ""))
        if w == a.window:
            kept = why
    if said:
        print(f"\n| Cause, {a.window} s | Misses |\n|---|---|\n" + "\n".join(f"| {k} | {n} |" for k, n in kept.most_common()))


if __name__ == "__main__":
    main()
