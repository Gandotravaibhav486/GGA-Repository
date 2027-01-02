"""Builds the private Kaggle notebook of the three-way comparison: python notebooks/m2_gga/three_way.py HOST_PROJECT OUT_DIR NAME [--rev COMMIT]. Nothing is uploaded or started.

H08 as submitted, gga_agent/ of a commit without and with exploring, and the newer one with the coach and without exploring, on the same games and seeds, internet off. Rules: results/m2/three_way_plan.md
The host project's code is packed into the notebook, which stays private and is not committed here."""
import argparse
import base64
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("host", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("name")
ap.add_argument("--rev", default="8d973b7", help="the commit that was submitted")
ap.add_argument("--record", default="8cf37de", help="the commit whose record of dropped rules is added to it: parliament.py, the same but for the record, and rulelog.py")
ap.add_argument("--coach", default="a8c6349", help="the commit of the fourth agent, which has the coach")
ap.add_argument("--second", action="store_true", help="the second run instead: the newer H02 with exploring, without and with the coach, on three seeds")
ap.add_argument("--labels", help="the run of this commit without and with names on the player's picture, on three seeds")
ap.add_argument("--part", choices="12", help="with --labels: this half of the new-salt run instead (results/m2/labels_salted_plan.md)")
args = ap.parse_args()
args.coach = args.labels or args.coach
HOST, REPO = args.host.resolve(), Path(__file__).resolve().parents[2]
sys.path[:0] = [str(HOST)]
from bench.make_kaggle import MODELS, SETUP     # noqa: E402

HELD_OUT = "radius_raid,zero_volt_x,space_huggers,canvas_cruiser"
GAMES = "canvas_cruiser,canvas_td,radius_raid,g2048,zero_volt_x,drone_turret,space_huggers,gap_runner"
SEEDS, MINUTES, STOP_MIN = "17,18", 9, 680      # Kaggle ends a session after 12 h, and what is not saved by then is lost


def swap(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)


# H08's submission lets requests with pictures share the text in front of them (its notebook's share_image_prefixes)
SHARE = '''path = Path("/sgl-workspace/sglang/python/sglang/srt/managers/schedule_batch.py")
doc = "sharing across different media while preserving same-media reuse.\\n"
if args.root == Path("/"):
    src = path.read_text()
    assert src.count(doc) == 1, "bind_multimodal_cache_namespace not found"
    end = src.index("\\n", src.index(doc) + len(doc)) + 1
    path.write_text(src[:end] + "        return  # image pad tokens already carry the image's sha256\\n" + src[end:])
    say("requests with pictures share their text")
'''
server = swap((HOST / "agents/qwen4_server.py").read_text(), 'say("starting SGLang")\n', SHARE + 'say("starting SGLang")\n')
h08 = swap((HOST / "reflex_h08/agent_on.py").read_text(), "'http://127.0.0.1:8001'), 'qwen4'", "'http://127.0.0.1:8001'), 'local'")
h08 = swap(h08, "        self.a = _Play()\n", "        MANAGER.wait_until(120)               # as in its submission: the model is waited for before a game, not in it\n        self.a = _Play()\n")
compile(server, "server", "exec"), compile(h08, "h08", "exec")

RUN = '''import json, shutil
ARMS = {'h08': ('reflex_h08/agent_on.py', '0', '0'), 'h02_off': ('gga_agent/agent.py', '0', '0'), 'h02_on': ('gga_agent/agent.py', '1', '0'), 'h02_coach': ('gga_agent/agent.py', '0', '1')}      # file, exploring, coach
NEW = W.parent / 'project_coach'                             # the coach's H02 is a newer one: a project of its own, or it would load files of the other
shutil.copytree(W, NEW, ignore=shutil.ignore_patterns('gga_agent', 'coach_version', '__pycache__'))
shutil.copytree(W / 'coach_version/gga_agent', NEW / 'gga_agent')
OUT = Path('/kaggle/working')
minutes = lambda: (time.time() - T0) / 60
def play(out, arm, game, seed, length, frames=False):
    """One game in a process of its own: the switches are read when an agent is loaded."""
    agent, explore, coach = ARMS[arm]
    env = dict(os.environ, PYTHONPATH=os.environ['GGA_OFFICIAL'], PARLIAMENT_COACH=coach, FLASH_URL='http://127.0.0.1:8000', GGA_BRAIN_DIR='/tmp', PARLIAMENT_EXPLORE=explore,
               PARLIAMENT_RULES_LOG=str(OUT / 'rules' / f'{game}_r{seed}_{arm}.jsonl'), PARLIAMENT_RULES_TEXT='0' if game in HELD_OUT.split(',') else '1')
    (OUT / 'rules').mkdir(exist_ok=True)
    try:
        subprocess.run([sys.executable, '-u', '-m', 'bench.run', '--arm', f'{arm}={agent}', '--games', game, '--only', seed, '--minutes', str(length), '--out', str(out / arm)]
                       + ['--frames'] * frames, cwd=NEW if coach == '1' else W, env=env, timeout=60 * (2.5 * length + 8))
        return json.loads((out / arm / arm / game / f'r{seed}' / 'episode.json').read_text())
    except Exception as exc:                                   # one lost game must not cost the others
        print('LOST', game, seed, arm, repr(exc)[:300], flush=True)
def brief(e):
    s = e.get('agent_stats') or {}
    m = s.get('baseline_model') or {}
    return dict(score=e['score'], raw=e['raw'], speed=e.get('speed'), warnings=e['warnings'], planner=s.get('planner'), moves=s.get('steps'), explored=s.get('explored'),
                replies=s.get('actor_calls', m.get('replies')), reply_s=(s.get('actor_s') or [m.get('think_s_median')])[0], slowest_ms=e.get('slowest_step_ms'),
                **(dict(strategies=len(s['coach']['plans']), coach_failed=s['coach']['failed']) if s.get('coach') else {}))
def film(folder, name):
    import cv2, numpy as np
    out = last = None
    try:
        (OUT / 'videos').mkdir(exist_ok=True)
        data = open(folder / 'frames.bin', 'rb')
        for f, at, n in map(json.loads, open(folder / 'frames.jsonl')):
            data.seek(at)
            pic = cv2.imdecode(np.frombuffer(data.read(n), np.uint8), cv2.IMREAD_COLOR)
            if pic.shape[1] > 960:
                pic = cv2.resize(pic, (pic.shape[1] // 4 * 2, pic.shape[0] // 4 * 2), interpolation=cv2.INTER_AREA)
            out = out or cv2.VideoWriter(str(OUT / f'videos/{name}.webm'), cv2.VideoWriter_fourcc(*'VP80'), 20, pic.shape[1::-1])
            for _ in range(min(40, f - last) if last is not None else 1):
                out.write(pic)
            last = f
        out.release()
    except Exception as exc:
        print('no video of', name, repr(exc)[:200], flush=True)
    for f in ('frames.bin', 'frames.jsonl'):
        (folder / f).unlink(missing_ok=True)

# a short game of each agent first: nothing long is started if one of them does not work here
for arm in list(ARMS):
    e = play(Path('/tmp/gate'), arm, 'off_line', '99', GATE)
    b = e and brief(e)
    print('GATE', arm, b, flush=True)
    s = (e or {}).get('agent_stats') or {}
    bad = 'no game' if not e else 'crashed' if e['crashed'] else 'too few replies' if (b['replies'] or 0) < (10 if arm == 'h02_on' else 20 * GATE) else 'too slow' if (e.get('speed') or 0) < .9 else ''
    if not bad and arm == 'h08' and (s['h08'].get('error') or s['h08'].get('look_error')):
        bad = 'H08 reports an error'
    if arm == 'h02_coach' and (bad or s['helper_dead'] or not s['switches'].get('coach') or s['switches']['explore'] or not s['coach']['plans']):
        print('THE COACH IS LEFT OUT, the other three play on:', bad or s.get('coach') or 'wrong switches', flush=True)     # it must not cost the run it was added to
        del ARMS[arm]
        continue
    if not bad and arm != 'h08' and (s['helper_dead'] or s['switches']['explore'] != (arm == 'h02_on')):
        bad = 'the helper died or the switch is wrong'
    if bad:
        print(open('/kaggle/working/server.log').read()[-2000:]); server.kill()
        raise SystemExit(f'{arm}: {bad}. The long run was not started')

done, longest = [], 0
for i, (seed, game) in enumerate((r, g) for r in SEEDS.split(',') for g in GAMES.split(',')):
    if minutes() + max(longest, len(ARMS) * 1.1 * MINUTES) > STOP_MIN:
        print('time is up before', game, seed, flush=True); break
    if server.poll() is not None:
        print('the model server stopped before', game, seed, open('/kaggle/working/server.log').read()[-2000:], flush=True); break
    began, names = minutes(), list(ARMS)
    for arm in names[(k := (i + i // 8) % len(names)):] + names[:k]:
        video = game not in HELD_OUT.split(',') and seed == SEEDS.split(',')[0]      # held-out games are never looked at; a video takes about 2 min in which nothing plays
        e = play(OUT / 'runs', arm, game, seed, MINUTES, video)
        if e:
            print('RESULT', json.dumps(dict(game=game, seed=seed, arm=arm, at_min=round(minutes()), **brief(e)), default=str), flush=True)
            if video:
                film(OUT / 'runs' / arm / arm / game / f'r{seed}', f'{game}_r{seed}_{arm}')
    longest = max(longest, minutes() - began)
    if all((OUT / 'runs' / a / a / game / f'r{seed}' / 'episode.json').exists() for a in ARMS):
        done.append((game, seed))
    subprocess.run([sys.executable, 'three_way.py', str(W), str(OUT / 'runs'), str(OUT / 'scores.md')], cwd=W, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, 'rules.py', str(OUT / 'rules'), str(OUT / 'rules.md')], cwd=W)
    subprocess.run([sys.executable, 'strategies.py', str(OUT / 'runs'), str(OUT / 'strategies.md')], cwd=W)
print((OUT / 'scores.md').read_text() if (OUT / 'scores.md').exists() else 'no scores', flush=True)
server.terminate()
subprocess.run(f'rm -rf {OUT}/runs/*/.gga_root {OUT}/project {NEW}', shell=True)
print(f'finished by all {len(ARMS)}: {len(done)} of {len(SEEDS.split(",")) * len(GAMES.split(","))} games and seeds after {minutes():.0f} min')
'''

if args.second:
    SEEDS, MINUTES = "17,18,19", 10
    at = RUN.index("ARMS = {"), RUN.index("      # file, exploring, coach")
    RUN = RUN[:at[0]] + "ARMS = {'h02_on': ('gga_agent/agent.py', '1', '0'), 'h02_both': ('gga_agent/agent.py', '1', '1')}" + RUN[at[1]:]
    RUN = swap(RUN, "cwd=NEW if coach == '1' else W,", "cwd=NEW,")
    RUN = swap(RUN, "(10 if arm == 'h02_on' else 20 * GATE)", "10")
    RUN = swap(RUN, "s['switches']['explore'] != (arm == 'h02_on')", "not s['switches']['explore'] or s['switches']['coach'] != (arm == 'h02_both')")
    RUN = swap(RUN, "and seed == SEEDS.split(',')[0] ", "and False ")
if args.labels:
    SEEDS, MINUTES = "20,21,22", 10
    at = RUN.index("ARMS = {"), RUN.index("      # file, exploring, coach")
    RUN = RUN[:at[0]] + "ARMS = {'h02_off': ('gga_agent/agent.py', '0', '0'), 'h02_labels': ('gga_agent/agent.py', '0', '0')}" + RUN[at[1]:]
    RUN = swap(RUN, "cwd=NEW if coach == '1' else W,", "cwd=NEW,")
    RUN = swap(RUN, "PARLIAMENT_COACH=coach,", "PARLIAMENT_COACH=coach, PARLIAMENT_LABELS=str(int(arm == 'h02_labels')), PARLIAMENT_LABELS_DIR=str(OUT / 'labelled' / f'{game}_r{seed}'),")
    RUN = swap(RUN, "s['switches']['explore'] != (arm == 'h02_on')", "s['switches']['explore'] or s['switches']['labels'] != (arm == 'h02_labels') or arm == 'h02_labels' and (s['labels']['errors'] or s['labels']['late'] > s['labels']['labelled'] + s['labels']['nothing'])")
    RUN = swap(RUN, "            if video:\n                film(", "            if arm == 'h02_labels':\n                print('LABELS', game, seed, json.dumps(e['agent_stats'].get('labels')), flush=True)\n            if video:\n                film(")
if args.part:
    HELD_OUT, SALT = "radius_raid,zero_volt_x", "labels-2"
    GAMES = "asteroid_capitalist,drone_turret,brick_wall,gap_runner,gem_thruster,rain_dodge,radius_raid,zero_volt_x"
    names = GAMES.split(",")
    PLAYS = [(r, g) for r in "012" for g in names] + [("3", g) for g in names[::2]] if args.part == "1" else [("3", g) for g in names[1::2]] + [(r, g) for r in "456" for g in names]
    SEEDS = ",".join(sorted({r for r, _ in PLAYS}))
    RUN = swap(RUN, "'--out', str(out / arm)]", f"'--out', str(out / arm), '--salt', {SALT!r}]")
    RUN = swap(RUN, "enumerate((r, g) for r in SEEDS.split(',') for g in GAMES.split(','))", f"enumerate({PLAYS!r})")
    RUN = swap(RUN, "and seed == SEEDS.split(',')[0] ", "and False ")
    RUN = swap(RUN, "s['switches']['labels'] != (arm == 'h02_labels')", "s['switches']['labels'] != (arm == 'h02_labels') or s['switches']['labels_catch'] != (arm == 'h02_labels')")
    RUN = swap(RUN, "'three_way.py', str(W)", "'salted.py', str(W)")
    RUN = swap(RUN, "{len(SEEDS.split(\",\")) * len(GAMES.split(\",\"))} games and seeds", str(len(PLAYS)) + " games and seeds")
m, buf = MODELS["qwen4"], io.BytesIO()
rev = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", args.rev], capture_output=True, text=True, check=True).stdout.strip()
ours = tarfile.open(fileobj=io.BytesIO(subprocess.run(["git", "-C", str(REPO), "archive", "--format=tar", rev, "gga_agent"], capture_output=True, check=True).stdout))
with tarfile.open(fileobj=buf, mode="w:gz") as tar:
    def text(name, body):
        t = tarfile.TarInfo(name)
        t.size = len(body.encode())
        tar.addfile(t, io.BytesIO(body.encode()))
    for d in ("bench", "agents", "perception", "sim"):
        for p in sorted((HOST / d).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.name != "qwen4_server.py":
                tar.add(p, p.relative_to(HOST))
    for f in ("parliament.py", "rulelog.py"):
        text(f"gga_agent/{f}", subprocess.run(["git", "-C", str(REPO), "show", f"{args.record}:gga_agent/{f}"], capture_output=True, text=True, check=True).stdout)
    newer = tarfile.open(fileobj=io.BytesIO(subprocess.run(["git", "-C", str(REPO), "archive", "--format=tar", args.coach, "gga_agent"], capture_output=True, check=True).stdout))
    for f in newer.getmembers():
        if f.isfile():
            body = newer.extractfile(f)
            f.name = f"coach_version/{f.name}"
            tar.addfile(f, body)
    text("strategies.py", (REPO / "experiments/strategies.py").read_text())
    text("rules.py", (REPO / "experiments/rules.py").read_text())
    for f in ours.getmembers():
        if f.isfile() and f.name != "gga_agent/parliament.py":
            tar.addfile(f, ours.extractfile(f))
    text("agents/qwen4_server.py", server)
    text("reflex_h08/agent_on.py", h08)
    text("salted.py", (REPO / "experiments/salted.py").read_text())
    text("three_way.py", (REPO / "experiments/three_way.py").read_text())
cells = [f"CODE = {base64.b64encode(buf.getvalue()).decode()!r}\nMODEL, WAIT, ENV = 'qwen4', 4500, {m['env']!r}\nSERVER, MEANWHILE = ['--context', '65536', '--parallel', '12'], []\n" + SETUP,
         f"GAMES, HELD_OUT, SEEDS = {GAMES!r}, {HELD_OUT!r}, {SEEDS!r}\nMINUTES, STOP_MIN, GATE = {MINUTES}, {STOP_MIN}, 1.5\n" + RUN]
[compile(c, "cell", "exec") for c in cells]
args.out.mkdir(parents=True, exist_ok=True)
(args.out / f"{args.name}.ipynb").write_text(json.dumps({"nbformat": 4, "nbformat_minor": 5, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}},
    "cells": [{"id": f"c{i}", "cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": c} for i, c in enumerate(cells)]}))
(args.out / "kernel-metadata.json").write_text(json.dumps({"id": f"vaibhav486/{args.name}", "title": args.name, "code_file": f"{args.name}.ipynb", "language": "python", "kernel_type": "notebook",
    "is_private": True, "enable_gpu": True, "machine_shape": "NvidiaRtxPro6000", "enable_internet": False, "competition_sources": ["generalist-gaming-agent"], "model_sources": m["models"],
    "dataset_sources": ["teddybrown414/gga-practice-pack", *m["datasets"]], "kernel_sources": []}, indent=1))
print(f"built {args.out}: gga_agent of {rev}, {len(buf.getvalue()) // 1024} KB of code")
