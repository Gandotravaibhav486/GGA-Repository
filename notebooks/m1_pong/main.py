"""Milestone M1 on Kaggle with the internet off: PoE-World learning Pong with a local Qwen-4.

1. Tests and two A0 cells, to compare this machine with the Mac.
2. A3: learn from the first SHORT frames, then again from the saved replies; both must give the same model.
3. Seeds: learn the same frames with seed 1 and count the rules it shares with seed 0.
4. A1, Pong, seed 0: learn from the whole demonstration, then score it as in Tables 2 and 3.
"""
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
from pathlib import Path

SHORT = 60
FULL_LIMIT_S = 3.5 * 3600     # stop learning the whole demonstration after this long; checkpoints are kept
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

env = dict(os.environ, SDL_VIDEODRIVER='dummy', OMP_NUM_THREADS='8', PYTHONHASHSEED='0',
           CUDA_VISIBLE_DEVICES='',      # weights are fitted on the CPU, as in the paper; the GPU belongs to Qwen-4
          
           PYTHONPATH=':'.join([SITE, str(POE), str(POE / 'OC_Atari'), str(POE / 'openai-hf-interface')]),
           POE_TOKENIZER=str(qwen4_server.model_dir() / 'tiktoken.model'))
WORK.mkdir()


def script(name, *args, log, timeout=3600, fatal=True):
    """Run a script behind the network guard; returns its output, or None if it failed or ran out of time."""
    start = time.time()
    with open(OUT / log, 'w') as f:
        try:
            rc = subprocess.run([sys.executable, str(REPO / 'offline/netguard.py'), str(REPO / name), *args],
                                cwd=WORK, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            save(**{log: dict(rc='out of time', seconds=round(time.time() - start))})
            return None
    text = (OUT / log).read_text()
    save(**{log: dict(rc=rc, seconds=round(time.time() - start))})
    if rc:
        print(text[-5000:], flush=True)
        if fatal:
            sys.exit(f'{name} failed')
        return None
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

CKPT = WORK / 'saved_checkpoints_Pong_basic2'


def learn(tag, *args, db, seed=0, timeout=3600):
    """Learn with PoE-World and keep the checkpoints in OUT/tag. Returns False if it did not finish."""
    ckpt = CKPT if seed == 0 else WORK / f'{CKPT.name}_s{seed}'
    shutil.rmtree(ckpt, ignore_errors=True)
    out = script('upstream/poe-world/run.py', '--config-name=pong_agent', 'post_synthesis_mode=nothing', f'seed={seed}',
                 f'database_path={OUT}/{db}', *args, log=f'{tag}.log', timeout=timeout, fatal=False)
    text = (OUT / f'{tag}.log').read_text()
    save(**{f'{tag}_info': dict(last_spending=[l for l in text.splitlines() if 'llm spending' in l][-1:],
                                truncated=text.count('hit the max_tokens limit'),
                                llm_errors=text.count('Exception occured'),
                                broken_programs=text.count('SOMETHING REALLY WRONG'),
                                failed_rules=text.count('Error while trying to execute a rule'))})
    if ckpt.exists():
        shutil.copytree(ckpt, OUT / tag, dirs_exist_ok=True)
    return out is not None


def compare(name, a, b):
    out = subprocess.run([sys.executable, str(REPO / 'experiments/compare_runs.py'), str(OUT / a), str(OUT / b)],
                         env=env, capture_output=True, text=True)
    save(**{name: out.stdout.strip().splitlines()[-1:] or out.stderr[-500:]})


short = ['obs_index=0', f'obs_index_length={SHORT}']
learn('short_s0', *short, db='short_s0.db')
learn('short_s1', *short, db='short_s1.db', seed=1)
compare('seeds_0_and_1', 'short_s0', 'short_s1')
learn('short_replay', *short, 'llm.base_url=http://127.0.0.1:9/v1', db='short_s0.db', timeout=1200)
compare('a3_replay', 'short_s0', 'short_replay')

if learn('full_s0', db='full_s0.db', timeout=FULL_LIMIT_S):
    for cell in ('pong_train', 'pong_random', 'pongalt_random'):
        out = script('experiments/a0_accuracy.py', '--cell', cell, '--method', 'poe', log=f'a1_{cell}.log')
        save(**{f'a1_{cell}': [l for l in out.splitlines() if l.startswith('{')]})
server.terminate()
