"""What became of every rule the model wrote: python experiments/rules.py FOLDER_OF_JSONL [OUT.md]. The files are written by gga_agent/rulelog.py."""
import json
import sys
from collections import Counter
from pathlib import Path


def read(path):
    """Per rule: kind, name, code, whether it is in use after the last fit that weighed it, and why not."""
    rules, sets = {}, []
    for a in map(json.loads, path.read_text().splitlines()):
        k = (a.get("kind"), a.get("id"))
        if a["what"] in ("written", "refused"):
            rules.setdefault(k, dict(kind=a["kind"], name=a.get("name"), code=a.get("code"), weight=None, best=None, why="never weighed: the game ended first"))
            if a["what"] == "refused":
                rules[k]["why"] = a["why"]
        elif a["what"] == "weighed":
            for i, w in a["used"].items():
                if r := rules.get((a["kind"], i)):
                    r.update(weight=w, best=max(w, r["best"] or 0), why=None)
            for i, why in a["dropped"].items():
                if r := rules.get((a["kind"], i)):
                    r.update(weight=None, why=why)
        elif a["what"] == "checked":
            sets.append(f"{'passed' if a['trusted'] else 'refused'} at {a['t']:.0f} s ({a['why']})")
        elif a["what"] == "repair":
            sets.append(f"rewrite at {a['t']:.0f} s {'better, offered' if a['better'] else 'no better'}")
    return list(rules.values()), sets


def report(folder):
    out = ["# What became of the rules Qwen-4 wrote", "", "In use: after the last fit. A rule dropped once can come back at a later one.", ""]
    for path in sorted(folder.glob("*.jsonl")):
        rules, sets = read(path)
        used = [r for r in rules if r["why"] is None]
        out += [f"## {path.stem}", "", f"{len(rules)} written, {len(used)} in use, {len(rules) - len(used)} dropped. Safety check: {'; '.join(sets) or 'never reached'}.", ""]
        out += ["| Why dropped | Rules |", "|---|---|"] + [f"| {why} | {n} |" for why, n in Counter(r["why"] for r in rules if r["why"]).most_common()] + [""]
        if any(r["name"] for r in rules):
            out += ["| Kind | In use (weight) | Dropped |", "|---|---|---|"]
            for g in sorted({r["kind"] for r in rules}, key=lambda g: (g != "player", g)):
                mine = [r for r in rules if r["kind"] == g]
                out.append(f"| {g} | {', '.join(f'''{r['name']} ({r['weight']})''' for r in mine if r['why'] is None) or 'none'} | {', '.join(r['name'] for r in mine if r['why']) or 'none'} |")
            out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    text = report(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(text) if len(sys.argv) > 2 else print(text)
