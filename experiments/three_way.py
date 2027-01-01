"""Scores of the three-way run: python experiments/three_way.py HOST_PROJECT RUNS_DIR [OUT.md]. Rules: results/m2/three_way_plan.md

Reads RUNS_DIR/<agent>/<agent>/<game>/r<seed>/episode.json. Only games and seeds that all agents finished count; an agent without a single game was left out of the run."""
import json
import math
import sys
from pathlib import Path

import numpy as np

ARMS = dict(h08="H08", h02_off="H02, exploring off", h02_on="H02, exploring on", h02_coach="H02 with the coach, exploring off", h02_both="H02 with the coach, exploring on", h02_labels="H02 with names on the picture, exploring off")
PAIRS = ("h08", "h02_off"), ("h02_off", "h02_on"), ("h02_off", "h02_coach"), ("h08", "h02_on"), ("h08", "h02_coach"), ("h02_on", "h02_both"), ("h02_off", "h02_labels")


def counts(e):
    """Planner's share of moves (None for H08, which has no planner), model replies, typical reply time."""
    s = e.get("agent_stats") or {}
    if "actor_calls" in s:
        return None, s["actor_calls"], (s.get("actor_s") or [None])[0]
    m = s.get("baseline_model") or {}
    return s.get("planner", 0) / max(1, s.get("steps", 0)), m.get("replies", 0), m.get("think_s_median")


def load(runs):
    got = {}
    for a in [a for a in ARMS if not list(Path(runs).glob(f"{a}/{a}/*/r*/episode.json"))]:
        del ARMS[a]
    for a in ARMS:
        for p in sorted(Path(runs).glob(f"{a}/{a}/*/r*/episode.json")):
            e = json.loads(p.read_text())
            if not e["crashed"]:
                got.setdefault((e["game"], e["repeat"]), {})[a] = e
    return {k: v for k, v in sorted(got.items()) if len(v) == len(ARMS)}, sorted(k for k, v in got.items() if len(v) < len(ARMS))


def compare(plays, a, b, bootstrap):
    games = {}
    for (g, _), v in plays.items():
        games.setdefault(g, []).append(v[b]["score"] - v[a]["score"])
    d = [x for v in games.values() for x in v]
    up, down, need = sum(x > 1e-9 for x in d), sum(x < -1e-9 for x in d), math.ceil(.75 * len(d))
    mean, lo, hi = bootstrap(list(games.values()))
    clear = None if len(d) < 12 else b if up >= need and mean > 0 else a if down >= need and mean < 0 else ""
    return dict(mean=mean, lo=lo, hi=hi, up=up, down=down, n=len(d), need=need, clear=clear)


def report(plays, left_out, bootstrap):
    games = sorted({g for g, _ in plays})
    avg = lambda a, g: np.mean([v[a]["score"] for (x, _), v in plays.items() if x == g])
    out = ["| Game | Seed | " + " | ".join(ARMS.values()) + " |", "|---" * (len(ARMS) + 2) + "|"]
    out += [f"| {g} | {r} | " + " | ".join(f"{v[a]['score']:.3f}" for a in ARMS) + " |" for (g, r), v in plays.items()]
    total = {a: float(np.mean([avg(a, g) for g in games])) for a in ARMS}
    out += ["| **Average** | | " + " | ".join(f"**{total[a]:.3f}**" for a in ARMS) + " |", ""]
    res = {}
    for a, b in [p for p in PAIRS if set(p) <= set(ARMS)]:
        c = res[a, b] = compare(plays, a, b, bootstrap)
        said = "too few pairs to decide" if c["clear"] is None else f"{ARMS[c['clear']]} is clearly better" if c["clear"] else "no clear winner"
        out.append(f"- **{ARMS[b]} against {ARMS[a]}: {said}.** Difference {c['mean']:+.3f} (90% interval {c['lo']:+.3f} to {c['hi']:+.3f}); better in {c['up']}, worse in {c['down']} of {c['n']} pairs, {c['need']} needed.")
    may = [ARMS[b] for b in ARMS if b != "h08" and "h08" in ARMS and res["h08", b]["n"] >= 12 and total[b] >= total["h08"] and res["h08", b]["down"] <= res["h08", b]["n"] / 2]
    out += [f"- **H02 may be submitted again:** {'yes, ' + ' and '.join(may) if may else 'no' if 'h08' in ARMS else 'not decided here, H08 did not play'}.", "", "| Agent | Planner's share of moves | Model replies a game | Typical reply time |", "|---|---|---|---|"]
    for a in ARMS:
        c = [counts(v[a]) for v in plays.values()]
        times = [x[2] for x in c if x[2] is not None]
        out.append(f"| {ARMS[a]} | {'has none' if c[0][0] is None else format(np.mean([x[0] for x in c]), '.1%')} | {np.mean([x[1] for x in c]):.0f} | {format(np.median(times), '.2f') + ' s' if times else '-'} |")
    warn = [f"{g} seed {r}, {ARMS[a]}: {', '.join(v[a]['warnings'])}" for (g, r), v in plays.items() for a in ARMS if v[a]["warnings"]]
    out += ["", "Warnings: " + ("; ".join(warn) or "none") + ".", "Left out, not finished by all: " + (", ".join(f"{g} seed {r}" for g, r in left_out) or "none") + "."]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    sys.path[:0] = [sys.argv[1]]
    from bench.compare import bootstrap
    plays, left_out = load(sys.argv[2])
    text = report(plays, left_out, bootstrap) if plays else "No game was finished by all agents.\n"
    print(text)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(text)
