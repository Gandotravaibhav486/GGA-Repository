"""What a key press sets off, and what is worth going to. Both are read off the film; nothing here knows a game.

Without them a program can move everything rightly and still leave the planner nothing to choose by: in games of steps a tap of a key moves the player a square, which
a rule about held keys cannot say; and where nothing within two seconds scores, every plan is worth the same.

A goal is a kind of thing whose touches were followed by points on film, clearly more often than points come anyway: the score of many games just runs on, and
what the vision model calls a pickup is often none. Without such evidence there is no goal, and a program that then offers no choice is still refused.
Goals only break ties: they count a hundredth of what a point does. PoE-World's planner, too, looks for contacts with things when no reward is near."""
import math
from bisect import bisect
from collections import Counter, defaultdict

import numpy as np

TAP_S, FEWEST, AGAIN, ALIKE, PART = 10, 4, 2, .15, .15      # frames a press is followed; presses that must have worked, and once another key has the same step; spread allowed; share of the way that counts as under way
SOON, TIE = 24, .01                               # frames after a touch in which points count as its doing (the score is read every 12); weight of a goal beside a point
TOUCHES, MOST, LIFT, CHANCE = 2, .5, 2, .05       # a goal: least touches with points, their share of all touches, how many times the usual rate that is, how likely by luck

TABLE = '''
def table(text):
    """Rows of a name and numbers, kept as text so that the search for better numbers leaves what was measured alone."""
    return [[row.split()[0], *map(float, row.split()[1:])] for row in text.split(";") if row]

'''

STEPS = '''
plain_init = init_extra

def init_extra(history):
    """Keys held at the start count as pressed just then, unless the player moved a moment ago: then it was that press."""
    extra, path = plain_init(history), [s.me for s in history[-int(DELAY + LASTS) - 1:]]
    path = [o for o in path if o is not None]
    extra["tap_fresh"] = not path or max(abs(path[-1].x - path[0].x), abs(path[-1].y - path[0].y)) < 4
    return extra

def taps(state, keys, me, own):
    """Moves the player as a fresh press of a key does: after DELAY frames, for LASTS frames, unless it was seen not to get on from there."""
    before, state.extra["tap_held"] = state.extra.get("tap_held", [] if state.extra.get("tap_fresh") else sorted(keys)), sorted(keys)
    todo = [[k, t + 1] for k, t in state.extra.get("tap_todo", []) if t + 1 < DELAY + LASTS]
    if me is not None:
        for k in sorted(keys):
            if k in TAPS and k not in before and not any(b == k and abs(me.x - x) < NEAR and abs(me.y - y) < NEAR for b, x, y in BLOCKED):
                todo = [[k, 0]]
    state.extra["tap_todo"] = todo
    for k, t in todo:
        if t >= DELAY:
            return TAPS[k][0] / LASTS, TAPS[k][1] / LASTS
    return own

'''

SEEK = '''
def reach(state):
    """Notes which goals the player has touched."""
    me = state.me
    if me is None or not GOALS:
        return
    got = state.extra.get("reached", [])
    new = [o.id for o in state.objects if o.kind in GOALS and o.id != me.id and o.id not in got and touches(me, o)]
    if new or not got:
        state.extra["reached"] = got + new

def nearer(state):
    """How far along the player is: goals touched, less the way to the nearest one left."""
    me, got = state.me, state.extra.get("reached", []) if state.extra else []
    if me is None or not GOALS:
        return 0.0
    far = math.hypot(state.width, state.height)
    left = [math.hypot(o.x - me.x, o.y - me.y) / far for o in state.objects if o.kind in GOALS and o.id != me.id and o.id not in got]
    return float(PULL) * (2.0 * len(got) - min(left, default=0.0))

'''


def taps(frames, at):
    """{"TAPS": {key: (dx, dy)}, "DELAY", "LASTS", "BLOCKED", "NEAR"}, or None when presses do not move the player by one and the same step each."""
    alive = lambda i, n: not any(f.get("dead") for f in frames[i:i + n])
    news = [(i, sorted(set(frames[i]["keys"]) - set(frames[i - 1]["keys"]))) for i in range(3, len(frames) - TAP_S)]
    news = [(i, k[0]) for i, k in news if len(k) == 1]
    went, when, stuck, size = defaultdict(list), [], [], []
    for n, (i, k) in enumerate(news):
        long = min(TAP_S, news[n + 1][0] - i if n + 1 < len(news) else TAP_S)
        me = frames[i]["me"]
        path = [at[i + t].get(me) for t in range(-2, long + 1)]
        if me is None or long < 5 or not alive(i - 2, long + 3) or None in path:
            continue
        path = np.array([p[2:4] for p in path], float)
        if np.abs(path[2] - path[0]).max() > 2 or np.abs(path[-1] - path[-2]).max() > 2:         # it came moving, or still goes on: no step
            continue
        size.append(max(at[i][me][4:6]))
        go = path[-1] - path[2]
        if np.abs(go).max() < 4:
            stuck.append((k, *path[2]))
            continue
        share = ((path[2:] - path[2]) @ go) / (go @ go)
        first, last = int(np.argmax(share > PART)), int(np.argmax(share > 1 - PART))
        went[k].append((*go, *path[2]))
        when.append((first - 1, last - first + 1))
    out, one = {}, 0.0
    for k, v in sorted(went.items(), key=lambda a: (-len(a[1]), a[0])):
        v = np.array(v)[:, :2]
        mid = np.median(v, 0)
        far = np.abs(mid).max()
        like = bool(out) and abs(far - one) <= ALIKE * one            # as long as the step of a key that is known: fewer presses will do
        if len(v) >= (AGAIN if like else FEWEST) and np.median(np.abs(v - mid).max(1)) <= ALIKE * far:
            out[k] = tuple(round(float(q), 1) if abs(q) > ALIKE * far else 0.0 for q in mid)
            one = one or far
    if not out:
        return None
    (delay, lasts), _ = Counter(when).most_common(1)[0]
    near = .4 * float(np.median(size))
    free = [(k, v[2], v[3]) for k in out for v in went[k]]
    blocked = []
    for k, x, y in stuck:
        same = lambda a: a[0] == k and abs(a[1] - x) < near and abs(a[2] - y) < near
        if k in out and not any(map(same, free)) and not any(map(same, blocked)):
            blocked.append((k, round(float(x), 1), round(float(y), 1)))
    return dict(TAPS=out, DELAY=max(0, delay), LASTS=max(1, lasts), BLOCKED=blocked[-80:], NEAR=round(near, 1))


def touching(a, b, pad=2):
    return abs(a[2] - b[2]) < (a[4] + b[4]) / 2 + pad and abs(a[3] - b[3]) < (a[5] + b[5]) / 2 + pad


def goals(frames, at, sought=None):
    """(kinds worth reaching, usual rise of the score, {kind: how its touches ended}, share of moments followed by points anyway).
    sought: {frame: (kind, what came)}, kept from film to film. When the agent touched things on purpose (gga_agent/explore.py), only that counts: nothing else was
    being done then, while in play points may come of something else, such as shooting what comes near."""
    known = [(i, f["score"]) for i, f in enumerate(frames) if f.get("score") is not None]
    index = [i for i, _ in known]

    def score(i):
        k = bisect(index, i) - 1
        return known[k][1] if k >= 0 else None

    def after(i, back=2):
        """"end", "score" or "nothing": what the next moments brought; None where the film does not say."""
        if i + SOON >= len(frames):
            return None
        if any(f.get("dead") for f in frames[i:i + SOON + 1]):
            return "end"
        a, b = score(max(0, i - back)), score(i + SOON)
        return None if a is None or b is None else "score" if b > a else "nothing"
    sought = {} if sought is None else sought
    for i, f in enumerate(frames):
        if f.get("touched") and (what := after(i, 14)):            # noted when it was over
            sought[f["f"]] = f["touched"], what
    for i, f in enumerate(frames):                                 # points that came later in the same run may be its doing too: no proof for it, but none against it
        if f.get("touched") and sought.get(f["f"], ("", ""))[1] == "nothing":
            end = next((j for j in range(i, len(frames)) if frames[j].get("dead")), len(frames))
            here = [s for j, s in known if i + SOON < j < end]
            if here and score(i + SOON) is not None and max(here) > score(i + SOON):
                sought[f["f"]] = f["touched"], "later"
    seen, usual, before = defaultdict(Counter), Counter(), set()
    for i, f in enumerate(frames):
        if f.get("dead") or f["me"] not in at[i]:
            before = set()
            continue
        me = at[i][f["me"]]
        now = {o[1] for k, o in at[i].items() if k != f["me"] and touching(me, o)}
        what = after(i)
        usual[what] += 1
        if what:
            for kind in now - before:
                seen[kind][what] += 1
        before = now
    if sought:
        seen = defaultdict(Counter)
        for kind, what in sought.values():
            seen[kind][what] += 1
    rate = usual["score"] / max(1, usual["score"] + usual["nothing"] + usual["end"])
    out = []
    for kind, s in seen.items():
        n, k = sum(s.values()) - s["later"], s["score"]
        luck = sum(math.comb(n, j) * rate ** j * (1 - rate) ** (n - j) for j in range(k, n + 1))
        if k >= TOUCHES and k > s["end"] and k >= max(MOST, LIFT * rate) * n and luck < CHANCE:
            out.append(kind)
    rises = [b - a for (_, a), (_, b) in zip(known, known[1:]) if b > a]
    return sorted(out), float(np.median(rises)) if rises else 1.0, {k: dict(v) for k, v in seen.items()}, round(rate, 3)


def constants(taps=None, kinds=None, point=1.0):
    """The measured values as lines of the program. taps, kinds: None leaves that part out."""
    out = [TABLE]
    if taps is not None:
        rows = lambda some: ";".join(" ".join(map(str, a)) for a in some)
        out += [f"TAPS = {{k: (x, y) for k, x, y in table({rows([(k, *v) for k, v in taps.get('TAPS', {}).items()])!r})}}", f"BLOCKED = table({rows(taps.get('BLOCKED', []))!r})",
                *(f"{k} = float({str(taps.get(k, 1))!r})" for k in ("DELAY", "LASTS", "NEAR"))]
    if kinds is not None:
        out += [f"GOALS = {tuple(kinds)!r}", f"PULL = {str(TIE * point)!r}"]
    return "\n".join(out) + "\n"
