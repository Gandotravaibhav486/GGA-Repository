"""Compare check A0 with the paper: python experiments/a0_table.py > results/A0.md"""
import json
import sys
from pathlib import Path

LIMIT = 0.05    # fixed in the plan before the check was run
# Paper Tables 2 (full) and 3 (partial): cell -> metric -> (PoE-World, WorldCoder)
PAPER = {'pong_train': {'full': (.51, .33), 'partial': (.88, .82)}, 'mr_train': {'full': (.75, .36), 'partial': (.93, .75)},
         'pong_random': {'full': (.06, .06), 'partial': (.66, .66)}, 'pongalt_random': {'full': (.03, .01), 'partial': (.76, .67)},
         'mr_random': {'full': (.31, .10), 'partial': (.76, .58)}, 'mralt_random': {'full': (.43, .12), 'partial': (.83, .65)}}

rows = [json.loads(p.read_text()) for p in (Path(__file__).parents[1] / 'results/a0').glob('*.json')]
print('# Check A0: the published models, evaluated here without any LLM call\n')
print('PoE-World: seed 0 only (the only one published). WorldCoder: mean of seeds 0-2.\n')
print('| Cell | Metric | Method | Paper | Ours | Difference | Within 0.05 |\n|---|---|---|---|---|---|---|')
worst, failed, cells = 0, 0, 0
for cell, metrics in PAPER.items():
    for metric, paper in metrics.items():
        for method, value, seeds in (('poe', paper[0], 1), ('worldcoder', paper[1], 3)):
            got = [r[metric] for r in rows if r['cell'] == cell and r['method'] == method]
            assert len(got) == seeds, (cell, method, len(got))
            ours = sum(got) / len(got)
            ok = abs(ours - value) <= LIMIT
            worst, failed, cells = max(worst, abs(ours - value)), failed + (not ok), cells + 1
            print(f'| {cell} | {metric} | {method} | {value:.2f} | {ours:.3f} | {ours - value:+.3f} | {"yes" if ok else "NO"} |')
print(f'\n**{"FAILED" if failed else "PASSED"}: {cells - failed} of {cells} cells within {LIMIT}. Largest difference: {worst:.3f}.**')
sys.exit(bool(failed))
