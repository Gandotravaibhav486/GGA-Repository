"""Builds the private submission notebook of the parliament agent: python notebooks/m2_gga/submit.py HOST_PROJECT OUT_DIR NAME [--rev COMMIT] [--minutes N]. Nothing is uploaded or submitted.

It is the host project's submission notebook with gga_agent/ of a commit (HEAD if none is named) packed in. Run the ordinary way it starts Qwen-4, plays the four public games and
writes the placeholder that makes the version submittable only if the agent works in all of them; in the scored rerun it serves the agent to the competition's gateway."""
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
ap.add_argument("--rev", default="HEAD")
ap.add_argument("--minutes", type=float, default=10)
args = ap.parse_args()
HOST, REPO = args.host.resolve(), Path(__file__).resolve().parents[2]
sys.path[:0] = [str(HOST)]
from bench import make_submission as M     # noqa: E402
from bench.make_kaggle import MODELS       # noqa: E402


def swap(text, *pairs):
    for a, b in pairs:
        assert text.count(a) == 1, (a, text.count(a))
        text = text.replace(a, b)
    return text


rev = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", args.rev], capture_output=True, text=True, check=True).stdout.strip()
ours = tarfile.open(fileobj=io.BytesIO(subprocess.run(["git", "-C", str(REPO), "archive", "--format=tar", rev, "gga_agent"], capture_output=True, check=True).stdout))
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:gz") as tar:
    for d in ("bench", "agents", "perception", "sim"):
        for p in sorted((HOST / d).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                tar.add(p, p.relative_to(HOST))
    for m in ours.getmembers():
        if m.isfile():
            tar.addfile(m, ours.extractfile(m))
agent = swap(M.AGENT, ("from agents import KIND, llm", "from agents import llm\nfrom gga_agent import agent as parliament"), ("class Agent(KIND.Agent)", "class Agent(parliament.Agent)"),
             ("agents/KIND.py of the project", f"gga_agent/agent.py at {rev}"), ('sys.path.insert(0, os.environ["GGA_PROJECT"])', 'sys.path[:0] = [os.environ["GGA_PROJECT"], os.environ["GGA_PROJECT"] + "/agents"]'))
start = swap(M.START, ("PYTHONPATH=str(official)", "PYTHONPATH=os.pathsep.join(map(str, (official, W, W / 'agents')))"))
serve = swap(M.SERVE, ("time.time() - T0 > 900:", "time.time() - T0 > 4500:"))       # a slow disk must not spoil the check; the scored rerun goes on without the model until it is there
compile(agent, "agent.py", "exec")
m = MODELS["qwen4"]
cells = [f"CODE = {base64.b64encode(buf.getvalue()).decode()!r}\nKIND, CHECK, MINUTES, READY_S, ENV = 'live', 'asteroid_capitalist,blarglike,cavebots,off_line', {args.minutes}, 780, {m['env']!r}\n"
         f"SERVER = ['--context', '65536', '--parallel', '12']\nAGENT = {agent!r}\n" + start, serve]
[compile(c, "cell", "exec") for c in cells]
args.out.mkdir(parents=True, exist_ok=True)
(args.out / f"{args.name}.ipynb").write_text(json.dumps({"nbformat": 4, "nbformat_minor": 5, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}},
    "cells": [{"id": f"c{i}", "cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": c} for i, c in enumerate(cells)]}))
(args.out / "kernel-metadata.json").write_text(json.dumps({"id": f"vaibhav486/{args.name}", "title": args.name, "code_file": f"{args.name}.ipynb", "language": "python", "kernel_type": "notebook",
    "is_private": True, "enable_gpu": True, "machine_shape": "NvidiaRtxPro6000", "enable_internet": False, "competition_sources": ["generalist-gaming-agent"], "model_sources": m["models"],
    "dataset_sources": ["teddybrown414/gga-practice-pack", *m["datasets"]], "kernel_sources": []}, indent=1))
print(f"built {args.out} with gga_agent of {rev} ({len(buf.getvalue()) // 1024} KB of code)")
