"""Rebuild the authors' published PoE-World models (seed 0) as checkpoints that their own code can load.

They published the learned models as text only. Weights are printed to 2 decimals, so they are close to the
originals but not exact. Each expert's time window is not printed; it is read back from the length of the
value sequence that the expert sets.

    python experiments/shipped_models.py <output folder>
"""
import ast
import re
import sys
from pathlib import Path

import dill as pickle

POE = Path(__file__).resolve().parents[1] / 'upstream/poe-world'
FILES = {'Pong_basic2': 'pong_world_model_seed0.txt', 'MontezumaRevenge_basic17': 'mr_world_model_seed0.txt'}
CREATION_KEYWORD = 'create'     # how learners/obj_model_learner.py separates creation experts


def window(rule):
    """Number of past steps an expert looks at; -1 when it only uses the current state."""
    found = re.findall(r'SeqValues\((\[.*?\])\)', rule)
    if 'SeqValues(' in rule and not found:
        raise ValueError(f'Cannot read the value sequence in:\n{rule}')
    return max((len(ast.literal_eval(f)) for f in found), default=-1)


def parse(text):
    models = {}
    for section in re.split(r'(?m)^-+ Object type: ', text)[1:]:
        obj_type, body = re.match(r'(\S+) -+\n(.*)', section, re.S).groups()
        chunks = re.split(r'(?m)^(Expert|Constraint) #\d+ for obj_type \S+(?: with weight = (-?[\d.]+))?\n', body)
        assert not chunks[0].strip(), chunks[0][:200]
        experts, constraints = [], []
        for kind, weight, rule in zip(chunks[1::3], chunks[2::3], chunks[3::3]):
            rule = rule.strip('\n') + '\n'
            if kind == 'Expert':
                experts.append((rule, float(weight)))
            else:
                constraints.append(rule)
        models[obj_type] = experts, constraints
    return models


def checkpoint(experts, constraints):
    """The 11-item list that ObjModelLearner.save() writes."""
    out = []
    for creation in (False, True):
        part = [(r, w) for r, w in experts if (CREATION_KEYWORD in r) == creation]
        out += [[r for r, _ in part], [w for _, w in part], [True] * len(part), [window(r) for r, _ in part], []]
    return out + [constraints]


def build(folder):
    counts = {}
    for name, file in FILES.items():
        models = parse((POE / file).read_text())
        for obj_type, (experts, constraints) in models.items():
            path = Path(folder) / f'saved_checkpoints_{name}' / obj_type / 'final.pickle'
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'wb') as f:
                pickle.dump(checkpoint(experts, constraints), f)
        counts[name] = (sum(len(e) for e, _ in models.values()), sum(len(c) for _, c in models.values()))
    return counts


if __name__ == '__main__':
    print(build(sys.argv[1]))
