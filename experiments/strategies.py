"""Every strategy the coach wrote, with the score before and after: python experiments/strategies.py RUNS_DIR [OUT.md]. From the episode.json files; gga_agent/coach.py keeps them."""
import json
import sys
from pathlib import Path


def report(folder):
    out = ["# The coach's strategies", "", "Score: as read from the screen when the strategy was asked for, and when the next one was. A run that ended in between can set it back. A change need not be the strategy's doing.", ""]
    for path in sorted(folder.rglob("episode.json")):
        e = json.loads(path.read_text())
        a = e.get("agent_stats") or {}
        c = a.get("coach")
        if not c:
            continue
        out += [f"## {e['game']}, {e['arm']}, seed {e['repeat']}", "", f"Final score {e['score']:.3f}. Asked {c['asked']} times, {c['failed']} failed, {c['dropped']} thrown away because the exploring began.", "",
                "| Time | Strategy | What it had learned | Score before | after | Runs ended |", "|---|---|---|---|---|---|"]
        cell = lambda v: str(v).replace("|", "/")
        out += [f"| {p['t']:.0f} s | {cell(p.get('strategy', 'not kept'))} | {cell(p.get('learned', 'not kept'))} | {p['score']} | {p['score_after']} | {p['ended']} |" for p in c["plans"]] + [""]
    return "\n".join(out)


if __name__ == "__main__":
    text = report(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(text) if len(sys.argv) > 2 else print(text)
