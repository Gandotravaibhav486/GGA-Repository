"""Do two learning runs hold the same rules and weights? python experiments/compare_runs.py <checkpoints A> <B>

Check A3 passes when every object type has the same rules, in the same order, with weights within 1e-4.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'upstream/poe-world'), str(ROOT / 'upstream/poe-world/OC_Atari')]

import dill


def load(path):
    with open(path, 'rb') as f:
        d = dill.load(f)
    return list(zip(d[0], map(float, d[1]))) + list(zip(d[5], map(float, d[6]))), d[10]


def compare(a, b):
    types = sorted(p.parent.name for p in Path(a).glob('*/final.pickle'))
    assert types == sorted(p.parent.name for p in Path(b).glob('*/final.pickle')), 'different object types'
    rows, same = {}, bool(types)
    for t in types:
        (ra, ca), (rb, cb) = load(Path(a) / t / 'final.pickle'), load(Path(b) / t / 'final.pickle')
        wa, wb = dict(ra), dict(rb)
        shared = wa.keys() & wb.keys()
        gap = max((abs(wa[r] - wb[r]) for r in shared), default=0.0)
        same &= [r for r, _ in ra] == [r for r, _ in rb] and ca == cb and gap <= 1e-4
        rows[t] = dict(rules_a=len(wa), rules_b=len(wb), shared=len(shared), max_weight_gap=round(gap, 6))
    return dict(identical=same, types=rows)


if __name__ == '__main__':
    print(json.dumps(compare(*sys.argv[1:3])))
