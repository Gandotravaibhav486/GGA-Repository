"""Builds the private Kaggle notebook that plays the four public GGA games: python notebooks/m2_gga/build.py HOST_PROJECT OUT_DIR [--rerun NAME | --explore NAME GAME,... REPEAT,... | --badmoves NAME GAME,... REPEAT,...]

Three agents on the same games and seeds, 10 minutes each, one game at a time, internet off:
  base        the host project's baseline: Qwen-4 picks moves from the screen
  live        the host project's live agent: baseline plus a planner in one simulator written by Qwen-4
  parliament  the same, with the movement of the simulator made of weighted PoE-World rules (gga_agent/)
--explore instead plays games of parliament twice on the same seeds, without and with the exploring phase (gga_agent/explore.py).
--badmoves does so with the memory of bad moves (gga_agent/badmoves.py).
The host project's code is packed into the notebook, which stays private and is not committed here."""
import base64
import io
import json
import sys
import tarfile
from pathlib import Path

HOST, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
REPO = Path(__file__).resolve().parents[2]
RERUN = "--rerun" in sys.argv
FIRST = "gga-parliament-m2-four-games"
SWITCH = next((w for w in ("explore", "badmoves") if f"--{w}" in sys.argv), None)
EXPLORE = sys.argv[sys.argv.index(f"--{SWITCH}") + 1:][:3] if SWITCH else None
NAME = EXPLORE[0] if EXPLORE else sys.argv[sys.argv.index("--rerun") + 1] if RERUN else FIRST
sys.path[:0] = [str(HOST)]
from bench.make_kaggle import MODELS, SETUP

RUN = '''import json
GAMES = 'asteroid_capitalist,blarglike,cavebots,off_line'
ARMS = ['--arm', 'base=agents/baseline.py', '--arm', 'live=agents/live.py', '--arm', 'parliament=gga_agent/agent.py']
def play(*a, out):
    return subprocess.run([sys.executable, '-u', '-m', 'bench.run', *a, '--out', out], cwd=W).returncode
print('cores', os.cpu_count(), flush=True)
# does Qwen-4 write usable rules here at all? asked before hours are spent
play('--arm', 'parliament=gga_agent/agent.py', '--games', 'off_line', '--repeats', '1', '--minutes', '4', out='/kaggle/working/first')
e = json.loads(Path('/kaggle/working/first/parliament/off_line/r0/episode.json').read_text())
s = e['agent_stats']
notes = s.get('parliament', [])
print(e['score'], e['raw'], e['speed'], e['warnings'], flush=True)
for n in notes:
    print({k: v for k, v in n.items() if k != 'program'}, flush=True)
print([n['program'] for n in notes if n.get('program')][-1:], flush=True)
rounds = [n for n in notes if 'proposed' in n]
good = not e['crashed'] and not s['helper_dead'] and rounds and sum(n['proposed'] for n in rounds) >= 5 and any(sum(n['kept'].values()) for n in rounds) \
    and any(n.get('with_ends') for n in notes)       # programs that know what ends a run: missing in the first run
print('switches', s['switches'], flush=True)
print('ends', s.get('ends'), flush=True)
good = good and (not s['switches']['player'] or s['player']['used'] >= 10)                     # Qwen-4 names the player, and its answers are used
print('player questions', s.get('player'), flush=True)
if not good:
    print(open('/kaggle/working/server.log').read()[-2000:]); server.kill()
    raise SystemExit('Qwen-4 gave no usable rules: the full run was not started')
out = '/kaggle/working/runs/four'
import shutil
before = next((p for p in Path('/kaggle/input').rglob('runs/four/base') if p.is_dir()), None)
if RERUN:                                                    # the first run's games of the other two agents are kept, only parliament plays again
    assert before, 'the first run is not attached'
    for a in ('base', 'live'):
        shutil.copytree(before.parent / a, Path(out) / a)
    assert len(list(Path(out).glob('*/*/r*/episode.json'))) == 16
code = play(*ARMS, '--games', GAMES, '--repeats', '2', '--minutes', '10', '--budget-min', str(480 - (time.time() - T0) / 60), out=out)
subprocess.run([sys.executable, '-u', 'gga_report.py', str(W), out, '/kaggle/working/scores.md'], cwd=W)
server.terminate()
subprocess.run('rm -rf /kaggle/working/runs/*/.gga_root /kaggle/working/first/.gga_root /kaggle/working/project', shell=True)
assert code == 0
'''

PAIR = '''import json
codes, table = [], []
todo = [(g, r) for r in REPEATS.split(',') for g in GAMES.split(',')]
for i, (g, r) in enumerate(todo):
    for arm, on in (('without', '0'), ('with', '1'))[::1 if i % 2 == 0 else -1]:       # the switch is read when the agent is loaded: a process each; who goes first alternates
        if (time.time() - T0) / 60 > 225:
            print('time is up before', g, r, arm, flush=True); continue
        codes.append(subprocess.run([sys.executable, '-u', '-m', 'bench.run', '--arm', arm + '=gga_agent/agent.py', '--games', g, '--only', r, '--minutes', MINUTES,
                                     '--out', '/kaggle/working/runs/' + arm], cwd=W, env=dict(os.environ, PYTHONPATH=os.environ['GGA_OFFICIAL'], **{'PARLIAMENT_' + SWITCH.upper(): on})).returncode)
        e = json.loads(Path(f'/kaggle/working/runs/{arm}/{arm}/{g}/r{r}/episode.json').read_text())
        s = e.get('agent_stats') or {}
        table.append((g, r, arm, e['score'], e['raw'], s.get('planner'), e['warnings']))
        print('RESULT', *table[-1], round((time.time() - T0) / 60), 'min', flush=True)
        print(SWITCH, s.get(SWITCH), 'baseline', s.get('baseline_model'), 'log', s.get('log'), flush=True)
        if s and (s['helper_dead'] or s['switches'][SWITCH] != (on == '1')) and len(table) < 3:
            server.kill(); raise SystemExit('the helper died or the switch is wrong: stopped')
print(*table, sep=chr(10))
server.terminate()
subprocess.run('rm -rf /kaggle/working/runs/*/.gga_root /kaggle/working/project', shell=True)
assert not any(codes)
'''

m, buf = MODELS["qwen4"], io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:gz") as tar:
    for root, names in ((HOST, ("bench", "agents", "perception", "sim")), (REPO, ("gga_agent",))):
        for d in names:
            for p in sorted((root / d).rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts:
                    tar.add(p, p.relative_to(root))
    tar.add(REPO / "experiments/gga_report.py", "gga_report.py")
cells = [f"CODE = {base64.b64encode(buf.getvalue()).decode()!r}\nMODEL, WAIT, ENV = 'qwen4', {m['wait']}, {m['env']!r}\nSERVER, MEANWHILE = ['--context', '65536', '--parallel', '12'], []\n" + SETUP, f"SWITCH, GAMES, REPEATS, MINUTES = {SWITCH!r}, {EXPLORE[1]!r}, {EXPLORE[2]!r}, '10'\n" + PAIR if EXPLORE else f"RERUN = {RERUN}\n" + RUN]
[compile(c, "cell", "exec") for c in cells]
OUT.mkdir(parents=True, exist_ok=True)
(OUT / f"{NAME}.ipynb").write_text(json.dumps({"nbformat": 4, "nbformat_minor": 5, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}},
    "cells": [{"id": f"c{i}", "cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": c} for i, c in enumerate(cells)]}))
(OUT / "kernel-metadata.json").write_text(json.dumps({"id": f"vaibhav486/{NAME}", "title": NAME, "code_file": f"{NAME}.ipynb", "language": "python", "kernel_type": "notebook",
    "is_private": True, "enable_gpu": True, "machine_shape": "NvidiaRtxPro6000", "enable_internet": False, "competition_sources": ["generalist-gaming-agent"],
    "model_sources": m["models"], "dataset_sources": ["teddybrown414/gga-practice-pack", *m["datasets"]], "kernel_sources": [f"vaibhav486/{FIRST}"] if RERUN else []}, indent=1))
print(f"built {OUT} ({len(buf.getvalue()) // 1024} KB of code)")
