"""Milestone M0 on Kaggle with the internet off: does PoE-World learn with a local Qwen-4?

Steps: install packages from the attached bundle, start Qwen-4, run the tests, repeat two A0 cells to compare
this machine with the Mac, then learn from the first FRAMES frames of the Pong demonstration.
"""
import json
import os
import subprocess
import sys
import tarfile
import time
from pathlib import Path

FRAMES = 60
OUT = Path('/kaggle/working')
WORK = Path('/tmp/work')
SITE = '/tmp/site'
report = {}


def save(**kw):
    report.update(kw)
    (OUT / 'report.json').write_text(json.dumps(report, indent=1))
    print(json.dumps(kw), flush=True)


bundle = next(Path('/kaggle/input').rglob('gga-parliament-code.tar.000')).parent
with tarfile.open(bundle / 'gga-parliament-code.tar.000') as t:
    t.extractall('/tmp/repo', filter='data')
REPO = Path('/tmp/repo')
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', '--target', SITE,
                *map(str, sorted(bundle.rglob('*.whl')))], check=True)
POE = REPO / 'upstream/poe-world'
sys.path.insert(0, str(REPO / 'offline'))
import qwen4_server

env = dict(os.environ, SDL_VIDEODRIVER='dummy', OMP_NUM_THREADS='8',
           PYTHONPATH=':'.join([SITE, str(POE), str(POE / 'OC_Atari'), str(POE / 'openai-hf-interface')]),
           POE_TOKENIZER=str(qwen4_server.model_dir() / 'tiktoken.model'))
WORK.mkdir()


def script(name, *args, log, timeout=3600):
    """Run a script behind the network guard; returns its output."""
    start = time.time()
    with open(OUT / log, 'w') as f:
        rc = subprocess.run([sys.executable, str(REPO / 'offline/netguard.py'), str(REPO / name), *args],
                            cwd=WORK, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=timeout).returncode
    text = (OUT / log).read_text()
    save(**{log: dict(rc=rc, seconds=round(time.time() - start))})
    if rc:
        print(text[-5000:], flush=True)
        sys.exit(f'{name} failed')
    return text


t = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', str(REPO / 'tests')], cwd=WORK,
                   env=env, capture_output=True, text=True)
save(tests=t.stdout.strip().splitlines()[-1:])
if t.returncode:
    print(t.stdout[-6000:], t.stderr[-2000:], flush=True)
    sys.exit('tests failed: not starting the model')

script('experiments/shipped_models.py', 'shipped', log='shipped.log')
script('upstream/poe-world/make_observations.py', 'task=Pong', 'debug_mode=True', log='obs_pong.log')
os.symlink('shipped/saved_checkpoints_Pong_basic2', WORK / 'saved_checkpoints_Pong_basic2')
for cell in ('pong_train', 'pong_random'):
    out = script('experiments/a0_accuracy.py', '--cell', cell, '--method', 'poe', log=f'a0_{cell}.log')
    save(**{f'a0_{cell}': [l for l in out.splitlines() if l.startswith('{')]})
(WORK / 'saved_checkpoints_Pong_basic2').unlink()     # from here on, learn from scratch

server, seconds = qwen4_server.start()
save(server_ready_seconds=round(seconds), gpu=subprocess.run(
    ['nvidia-smi', '--query-gpu=name,memory.used,memory.total', '--format=csv,noheader'], capture_output=True, text=True).stdout.strip())

out = script('upstream/poe-world/run.py', '--config-name=pong_agent', 'obs_index=0', f'obs_index_length={FRAMES}',
             'post_synthesis_mode=evaluate', 'eval.set=training', 'eval.mode=partial', f'database_path={OUT}/qwen4_pong.db',
             log='learn_pong.log', timeout=5400)
save(learn=dict(accuracy=[l for l in out.splitlines() if 'Final Accuracy' in l],
                last_spending=[l for l in out.splitlines() if 'llm spending' in l][-1:],
                truncated=out.count('hit the max_tokens limit'), llm_errors=out.count('Exception occured'),
                broken_programs=out.count('SOMETHING REALLY WRONG')))
subprocess.run(['cp', '-r', str(WORK / 'saved_checkpoints_Pong_basic2'), str(OUT)])
server.terminate()
