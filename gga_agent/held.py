"""Who answers the keys in games where they are held: the look whose speed changes the way a key points when it goes down, and much less often when none does. Works on
the film of the tracker, on every press there is, whoever made it; knows no game. Objects break up into many numbers, so what is counted is kinds (looks), one vote a press."""
import math
from collections import defaultdict

WAY = {**dict.fromkeys(("ArrowLeft", "a"), (-1, 0)), **dict.fromkeys(("ArrowRight", "d"), (1, 0)), **dict.fromkeys(("ArrowUp", "w", "Space"), (0, -1)), **dict.fromkeys(("ArrowDown", "s"), (0, 1))}
AFTER, BEFORE, LEAST = ((1, 5), (2, 6), (3, 8)), 3, .02        # frames in which the answer is looked for; frames that tell the speed before; sizes per frame that count
SIZE = 1.5                                                     # as many times bigger or smaller is another thing
SURE, CLEAR, VOTES = 4.0, 2.5, 5                               # log10 of the odds against chance; as many times more than the next look; presses answered.
# Set on films of 7 games: with the keys shifted in time nothing passed in 228 tries


def alike(p, q):
    """Whether two boxes are as big: a number that jumps to a thing of another size is the tracker's mistake, no movement."""
    return all(1 / SIZE < (a + 2) / (b + 2) < SIZE for a, b in zip(p[4:6], q[4:6]))


def answer(at, frames, i, who):
    """Change of speed of one object after frame i, in its sizes per frame, or None if it was not seen."""
    def speed(a, b):
        if a < 0 or b >= len(at) or who not in at[a] or who not in at[b] or not 0 < frames[b]["f"] - frames[a]["f"] <= 2 * (b - a):
            return None
        n, p, q = frames[b]["f"] - frames[a]["f"], at[a][who], at[b][who]
        if not alike(p, q) or not alike(p, at[i][who]):
            return None
        return (q[2] - p[2]) / n, (q[3] - p[3]) / n
    was = speed(i - BEFORE, i)
    now = [v for v in (speed(i + a, i + b) for a, b in AFTER) if v] if was else []
    if not now:
        return None
    size = max(6, min(at[i][who][4:6]))
    return max((((v[0] - was[0]) / size, (v[1] - was[1]) / size) for v in now), key=lambda v: math.hypot(*v))


def votes(frames):
    """{look: {key: [answers along the key]}}, {look: [changes when nothing was pressed]}."""
    at = [{o[0]: o for o in f["o"]} for f in frames]
    asked, idle = defaultdict(lambda: defaultdict(list)), defaultdict(list)

    def each(i):
        kinds = defaultdict(list)
        for who, o in at[i].items():
            if (v := answer(at, frames, i, who)):
                kinds[o[1]].append(v)
        return {k: tuple(sum(v[j] for v in vs) / len(vs) for j in (0, 1)) for k, vs in kinds.items()}
    quiet = 0
    for i in range(1, len(frames)):
        keys, last = frames[i]["keys"], frames[i - 1]["keys"]
        if frames[i].get("dead"):
            quiet = 0
            continue
        new = [k for k in keys if k not in last]
        if len(keys) == 1 and new and keys[0] in WAY:
            for kind, v in each(i).items():
                asked[kind][keys[0]].append(v[0] * WAY[keys[0]][0] + v[1] * WAY[keys[0]][1])
        quiet = 0 if keys else quiet + 1
        if quiet and quiet % 5 == 0 and not any(f["keys"] for f in frames[i:i + 6]):
            for kind, v in each(i).items():
                idle[kind].append(v)
    return asked, idle


def tail(k, n, p):
    """log10 of 1 / the chance of k or more of n."""
    return -math.log10(max(1e-30, sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))))


def evidence(frames):
    """[(how sure, look, presses answered, {key: (with it, against it, presses)})], best first."""
    asked, idle = votes(frames)
    out = []
    for kind, keys in asked.items():
        total, won, seen, sides = 0.0, 0, {}, {}
        for key, vs in keys.items():
            w = WAY[key]
            rest = [v[0] * w[0] + v[1] * w[1] for v in idle.get(kind, ())]
            good, bad = sum(v > LEAST for v in vs), sum(v < -LEAST for v in vs)
            seen[key] = good, bad, len(vs)
            by_itself = max((sum(v > LEAST for v in rest) + 1) / (len(rest) + 4), .1)       # few quiet moments: a quarter
            s = sides.setdefault(w[0] != 0, [0, 0, 0, 0.0])
            for m, v in enumerate((good, bad, len(vs), by_itself * len(vs))):
                s[m] += v
        for good, bad, n, by_itself in sides.values():             # opposite keys count together: what drifts one way answers one and defies the other
            total += max(0.0, tail(good, n, by_itself / n) - .3) if good > 2 * bad else 0
            total -= max(0.0, tail(bad, n, .25) - .3) if bad > good else 0
            won += good if good > 2 * bad else 0
        out.append((round(float(total), 2), kind, int(won), {k: tuple(map(int, v)) for k, v in seen.items()}))
    return sorted(out, key=lambda a: -a[0])


def who(frames):
    """(look, how sure, {key: ...}) of the player, or None while nothing stands out."""
    found = evidence(frames)
    if not found or found[0][0] < SURE or found[0][2] < VOTES or len(found) > 1 and found[0][0] < CLEAR * found[1][0]:
        return None
    return found[0][1], found[0][0], found[0][3]


def shown(frames, pics, kind, most=3):
    """[(JPEG, box)] of the things of that look that just answered a key, where the picture still exists: what the tracker is given as proof."""
    out, at = [], [{o[0]: o for o in f["o"]} for f in frames]
    same = [o for f in frames for o in f["o"] if o[1] == kind]
    usual = [0, 0, 0, 0, *(sorted(o[j] for o in same)[len(same) // 2] for j in (4, 5))] if same else None
    for i in range(len(frames) - 1, 0, -1):
        keys, jpeg = frames[i]["keys"], pics.get(frames[i]["f"])
        if jpeg is None or len(keys) != 1 or keys[0] not in WAY or keys == frames[i - 1]["keys"]:
            continue
        w, did = WAY[keys[0]], []
        for who, o in at[i].items():
            if o[1] == kind and alike(o, usual) and (v := answer(at, frames, i, who)) and v[0] * w[0] + v[1] * w[1] > LEAST:
                did.append(o)
        if len(did) == 1:
            out.append((jpeg, tuple(did[0][2:6])))
            if len(out) == most:
                break
    return out
