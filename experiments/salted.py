"""Scores of the new-salt run of names on the picture: python experiments/salted.py HOST_PROJECT RUNS_DIR[,RUNS_DIR] [OUT.md]. Rule: results/m2/labels_salted_plan.md

The two parts are judged together and only when both are there: a single part prints its scores and decides nothing."""
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import three_way as T                                      # noqa: E402

A, B, LEAST = "h02_off", "h02_labels", 45                  # pairs below which nothing is decided


def verdict(plays, bootstrap):
    games = {}
    for (g, _), v in plays.items():
        games.setdefault(g, []).append(v[B]["score"] - v[A]["score"])
    d = np.array([x for v in games.values() for x in v])
    rng = np.random.default_rng(0)                         # these games, other seeds
    means = np.mean([rng.choice(v, (10000, len(v))).mean(1) for v in map(np.array, games.values())], 0)
    lo, hi = np.quantile(means, [.025, .975])
    mean, wide = float(np.mean([np.mean(v) for v in games.values()])), bootstrap(list(games.values()))[1:]
    up, down = int((d > 1e-9).sum()), int((d < -1e-9).sum())
    said = "not decided, too few pairs" if len(d) < LEAST else "names help" if lo > 0 and up > down else "names hurt" if hi < 0 and down > up else "no clear difference"
    return said, f"- **{said}.** Difference {mean:+.3f} (95% interval for these games {lo:+.3f} to {hi:+.3f}; 90% interval if other games had been drawn {wide[0]:+.3f} to {wide[1]:+.3f}); better in {up}, worse in {down} of {len(d)} pairs."


def coverage(plays):
    out = ["| Game | Pairs | With names | of these moved on | Nothing named | Tracker late | Plain, average | Names, average |", "|---|---|---|---|---|---|---|---|"]
    for g in sorted({g for g, _ in plays}):
        v = [v for (x, _), v in plays.items() if x == g]
        c = [e[B]["agent_stats"]["labels"] for e in v]
        s = {k: sum(x[k] for x in c) for k in ("labelled", "moved", "nothing", "late", "errors")}
        n = max(1, s["labelled"] + s["nothing"] + s["late"] + s["errors"])
        out.append(f"| {g} | {len(v)} | {s['labelled'] / n:.0%} | {s['moved'] / max(1, s['labelled']):.0%} | {s['nothing'] / n:.0%} | {s['late'] / n:.0%} | {np.mean([e[A]['score'] for e in v]):.3f} | {np.mean([e[B]['score'] for e in v]):.3f} |")
    return "\n".join(out)


if __name__ == "__main__":
    sys.path[:0] = [sys.argv[1]]
    from bench.compare import bootstrap
    plays, left_out = {}, []
    for d in sys.argv[2].split(","):
        p, l = T.load(d)
        assert not set(p) & set(plays), "the same game and seed twice"
        plays, left_out = {**plays, **p}, left_out + l
    text = "No game was finished by both.\n"
    if plays:
        rest = [x for x in T.report(plays, left_out, bootstrap).split("\n") if not x.startswith("- **")]       # its rule is another run's
        text = verdict(plays, bootstrap)[1] + "\n\n" + coverage(plays) + "\n\n" + "\n".join(rest)
    print(text)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(text)
