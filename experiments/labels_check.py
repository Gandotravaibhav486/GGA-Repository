"""How right the names drawn by gga_agent/labels.py are, on the host project's recordings of development games with the answers a vision model gave there:
python experiments/labels_check.py HOST_PROJECT OUT_DIR [RECORDING [BEHIND [still]]]. BEHIND: frames the tracker is late; still: its boxes are not moved on. Writes some labelled pictures of every game and a table: names on the right sort of thing, things that got their name."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HOST, OUT, R = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "r0"
BEHIND, STILL = int(sys.argv[4]) if len(sys.argv) > 4 else 0, "still" in sys.argv[5:]
sys.path[:0] = [str(HOST), str(HOST / "agents"), str(HOST / "data/gga_official"), str(Path(__file__).resolve().parents[1])]
import cv2                                                 # noqa: E402
import numpy as np                                         # noqa: E402
from bench.guided_test import LATE, advice, clip, DRAWN, episode, inputs # noqa: E402
from gga_agent.labels import draw, Naming                  # noqa: E402

BAD, GOOD = {"enemy", "hazard"}, {"pickup", "goal"}
SORTS = dict(player={"YOU"}, crosshair={"YOU"}, enemy=BAD, hazard=BAD, spike=BAD, creep=BAD, car=BAD, meteor=BAD, spikes=BAD, nutrient=GOOD, potion=GOOD, apple=GOOD, food=GOOD, gem=GOOD, powerup=GOOD,
             coin=GOOD, battery=GOOD, brick=GOOD | BAD, turret={"helper"}, bullet={"projectile"}, ball={"projectile"})


def one(game):
    cv2.setNumThreads(1)
    frames, truth, steps = episode(HOST / "runs/p1/rec" / game / R)
    say = [(k, q, a, q + LATE[k]) for k, q, a in advice(game, int(R[1:]))]                # asked about these very recordings, on these very boxes
    keys, ptr = inputs(steps)
    h, w = cv2.imdecode(np.frombuffer(frames[min(frames)], np.uint8), 1).shape[:2]
    p, asked, at, pics = Naming(w, h), {}, None, []
    n = dict(game=game, frames=0, labelled=0, names=0, right=0, unknown=0, wrong={}, you=0, you_right=0, things=0, named=0, asked=len(say))
    for f in sorted(frames):
        at = ptr.get(f, at)
        for kind, q, a, to in say:
            if f == to:
                p.pointed(asked[q], a) if kind == "pointed" else p.named(asked[q], *a, quick=kind == "quick")
        p.update(f, frames[f], keys.get(f - 1, ()), at)
        if any(q == f for _, q, _, _ in say):
            asked[f] = p.question()
        if f < 200 or f % 20:
            continue
        late, p.marks = p.marks, {k: v for k, v in p.marks.items() if k <= f - BEHIND}
        things = p.marks.get(f - BEHIND) if STILL else p.newest(f)[0]
        p.marks = late
        t = truth.get(f) or {}
        if f % 320 == 0 and (not truth or (truth.get(f) or {}).get("phase") == "play"):
            pics.append(cv2.imdecode(np.frombuffer(draw(frames[f], (w, h), things) if things else frames[f], np.uint8), 1))
        if truth and t.get("phase") != "play":
            continue
        n["frames"] += 1
        n["labelled"] += bool(things)
        if not t:
            continue
        true = [o for o in (clip(o, *DRAWN.get(game, (0, 0, w, h))) for o in t["objects"]) if min(o["w"], o["h"]) >= 5]
        on = lambda b, o: abs(b[0] - o["x"]) <= max(12, .6 * o["w"]) and abs(b[1] - o["y"]) <= max(12, .6 * o["h"])
        for name, b in things:
            hit = [o["kind"] for o in true if on(b, o)]
            ok = any(name in SORTS.get(k, ()) for k in hit)
            if name == "YOU":
                n["you"] += 1
                n["you_right"] += ok
                continue
            n["names"] += 1
            n["right"] += ok
            if not ok:
                k = f"{name} on {'/'.join(sorted(set(hit))) or 'nothing known'}"
                n["wrong"][k] = n["wrong"].get(k, 0) + 1
        for o in true:
            if o["kind"] in SORTS and o["kind"] not in ("player", "crosshair"):
                n["things"] += 1
                n["named"] += any(name in SORTS[o["kind"]] and on(b, o) for name, b in things)
    if pics:
        k = 640 / pics[0].shape[1]
        pics = [cv2.resize(x, (640, round(x.shape[0] * k)), interpolation=cv2.INTER_AREA) if x.shape[:2] != pics[0].shape[:2] or k != 1 else x for x in pics[:4]]
        pics = [cv2.resize(x, (640, pics[0].shape[0])) for x in pics]
        pics += [np.zeros_like(pics[0])] * (-len(pics) % 2)
        cv2.imwrite(str(OUT / f"{game}.jpg"), np.vstack([np.hstack(pics[i:i + 2]) for i in range(0, len(pics), 2)]))
    return n


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    games = sorted(d.name for d in (HOST / "runs/p1/rec").iterdir() if (d / R).is_dir())
    with ProcessPoolExecutor(5) as ex:
        res = list(ex.map(one, games))
    (OUT / "labels.json").write_text(json.dumps(res, indent=1))
    pc = lambda a, b: f"{a / b:.0%} of {b}" if b else "-"
    print("| Game | Answers | Pictures with names | YOU on the player | Other names right | Things that got their name | Most common mistakes |\n|---|---|---|---|---|---|---|")
    for n in res:
        print(f"| {n['game']} | {n['asked']} | {pc(n['labelled'], n['frames'])} | {pc(n['you_right'], n['you'])} | {pc(n['right'], n['names'])} | {pc(n['named'], n['things'])} | {', '.join(f'{k} ({v})' for k, v in sorted(n['wrong'].items(), key=lambda q: -q[1])[:3])} |")
