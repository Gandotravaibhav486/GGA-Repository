"""Scores of a run on GGA games in the layout of the earlier results: python experiments/gga_report.py HOST_PROJECT RUN_DIR [OUT.md]

0 is doing nothing and 1 is the human reference score. Differences are against the baseline, with a 90% bootstrap interval over games and repeats
(the host project's bench/compare.py)."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [sys.argv[1]]
from bench.compare import bootstrap, load

ARMS = dict(base="Baseline", live="Live agent (one simulator)", parliament="PoE-World rules")
TITLES = dict(asteroid_capitalist="Asteroid Capitalist", blarglike="Blarglike", cavebots="Cavebots", off_line="Off Line")

run = Path(sys.argv[2])
data = load(run)
arms = [a for a in ARMS if a in data]
games = sorted({g for a in arms for g in data[a]})
mean = lambda a, g: np.mean([e["score"] for e in data[a][g].values()]) if data[a].get(g) else float("nan")
out = ["| Game | " + " | ".join(ARMS[a] for a in arms) + " | Difference, PoE-World rules - baseline |", "|---" * (len(arms) + 2) + "|"]
for g in games:
    out.append(f"| {TITLES.get(g, g)} | " + " | ".join(f"{mean(a, g):.3f}" for a in arms) + f" | {mean('parliament', g) - mean('base', g):+.3f} |")
out.append("| **Average** | " + " | ".join(f"**{np.mean([mean(a, g) for g in games]):.3f}**" for a in arms) + f" | **{np.mean([mean('parliament', g) - mean('base', g) for g in games]):+.3f}** |")
out.append("")
for a in arms:
    if a != "base":
        pairs = [[data[a][g][r]["score"] - data["base"][g][r]["score"] for r in data[a].get(g, {}) if r in data["base"].get(g, {})] for g in games]
        pairs = [p for p in pairs if p]
        if pairs:
            m, lo, hi = bootstrap(pairs)
            out.append(f"- {ARMS[a]} against the baseline: {m:+.3f} (90% interval {lo:+.3f} to {hi:+.3f}), {len(pairs)} games, {sum(map(len, pairs))} pairs.")
out += ["", "| Game | Repeat | Agent | Score | Raw score | Moves by the planner | Rules proposed / kept | Warnings |", "|---|---|---|---|---|---|---|---|"]
for g in games:
    for a in arms:
        for r, e in sorted(data[a].get(g, {}).items()):
            s = e.get("agent_stats") or {}
            notes = [n for n in s.get("parliament", []) if "proposed" in n]
            rules = f"{sum(n['proposed'] for n in notes)} / {sum(notes[-1]['kept'].values())}" if notes else "-"
            out.append(f"| {TITLES.get(g, g)} | {r} | {ARMS[a]} | {e['score']:.3f} | {e.get('raw')} | {s.get('planner', 0)} of {s.get('steps', e.get('steps'))} | {rules} | {'; '.join(e['warnings']) or 'none'} |")
text = "\n".join(out)
print(text)
if len(sys.argv) > 3:
    Path(sys.argv[3]).write_text(text + "\n")
