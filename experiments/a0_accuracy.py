"""Check A0: prediction accuracy of the authors' published models, with no LLM call (paper Tables 2 and 3).

Uses the authors' own evaluation functions. The only difference from eval.py is that each prediction is made
once and scored both ways ('full' = Table 2, 'partial' = Table 3); --mode reruns their loop unchanged.

    python offline/netguard.py experiments/a0_accuracy.py --cell mr_random --method poe --out results/a0
Run it in a working folder that holds saved_data/ and the checkpoints from shipped_models.py.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POE = ROOT / 'upstream/poe-world'
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
sys.path[:0] = [str(POE), str(POE / 'OC_Atari'), str(POE / 'openai-hf-interface')]

from hydra import compose, initialize_config_dir

CELLS = {'pong_train': ('pong_agent', 'training'), 'pong_random': ('pong_agent', 'random'),
         'pongalt_random': ('pong_alt_agent', 'random'), 'mr_train': ('montezuma_agent', 'training'),
         'mr_random': ('montezuma_agent', 'random'), 'mralt_random': ('montezuma_alt_agent', 'random')}


def load(cell, method, seed, extra=()):
    from classes.helper import StateTransitionTriplet, set_global_constants
    from data.atari import load_atari_observations
    import run
    name, eval_set = CELLS[cell]
    with initialize_config_dir(str(POE / 'conf'), version_base=None):
        config = compose(name, [f'method={method}', f'seed={seed}', f'eval.set={eval_set}',
                                'post_synthesis_mode=evaluate', 'database_path=unused.db', *extra])
    run.choose_provider(config.provider, config.llm)
    run.set_seed(config.random_seed)
    set_global_constants(config.task)
    obs, acts, states = load_atari_observations(config.task.replace('Alt', '') + config.obs_suffix)
    demo = [StateTransitionTriplet(obs[i], acts[i], obs[i + 1], input_game_state=states[i],
                                   output_game_state=states[i + 1]) for i in range(len(acts))]
    model = run.get_world_model_learner(config).synthesize_world_model(demo)
    model.clear_cache()
    return config, model


def score(config, model):
    import eval as authors
    from classes.helper import are_two_obj_lists_equal
    transitions = authors.grab_transitions(config)
    full = partial = 0
    for t in transitions:
        kw = {} if config.method == 'worldcoder' else dict(memory=t.input_state.memory, det=config.det_world_model)
        predicted = model.sample_next_scene(t.input_state, t.event, **kw)
        full += bool(are_two_obj_lists_equal(predicted, t.output_state))
        partial += authors.obj_lists_partial_match_score(predicted, t.output_state)
    n = len(transitions)
    return dict(n=n, full=full / n, partial=partial / n)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--cell', choices=CELLS, required=True)
    p.add_argument('--method', choices=['poe', 'worldcoder'], required=True)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--mode', choices=['full', 'partial'], help="run the authors' evaluation loop unchanged")
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    extra = ['worldcoder.use_shipped_code=True'] + ([f'eval.mode={a.mode}'] if a.mode else [])
    start = time.time()
    config, model = load(a.cell, a.method, a.seed, extra)
    if a.mode:
        import logging
        logging.basicConfig(level=logging.INFO)
        import eval as authors
        authors.evaluate_world_model(config, model)
        sys.exit()
    row = dict(cell=a.cell, method=a.method, seed=a.seed, **score(config, model), seconds=round(time.time() - start))
    print(json.dumps(row))
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / f'{a.cell}_{a.method}_s{a.seed}.json').write_text(json.dumps(row) + '\n')
