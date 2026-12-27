"""Start Qwen4-35B-A3B-FP8 on this machine (Kaggle, RTX Pro 6000, internet off) and wait until it answers.

Adapted from huikang/gga-public-solver (Apache-2.0): same SGLang bundle, CUDA bundle and server flags.
Changed here: text only, more requests at once, and a shorter context.

Kaggle inputs to attach:
    datasets  huikang/sglang-qwen4-cu130, huikang/cuda-13-0-nvcc
    model     huikang/qwen4-35b-a3b-fp8/Transformers/default/2
"""
import json
import os
import shlex
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

INPUT = Path('/kaggle/input')
PYTHON = '/opt/sglang/bin/python'
CACHE = '/tmp/sgl-cache'


def find(pattern):
    hits = sorted(INPUT.rglob(pattern))
    if not hits:
        raise FileNotFoundError(f'{pattern} not found under {INPUT}: attach the inputs listed in {__file__}')
    return hits[0].parent


def model_dir():
    for index in sorted(INPUT.rglob('model.safetensors.index.json')):
        if 'qwen4-35b-a3b-fp8' in str(index).lower():
            return index.parent
    raise FileNotFoundError('Qwen4-35B-A3B-FP8 is not attached')


def _precache(path):
    # Read the weights once in parallel, so the server loads them from memory.
    from concurrent.futures import ThreadPoolExecutor

    def read(p):
        with open(p, 'rb') as f:
            while f.read(64 << 20):
                pass

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(read, [p for p in path.rglob('*') if p.is_file()]))


def _unpack():
    bundle, cuda = find('sglang.tar.000'), find('cuda.tar.000')
    if not Path(PYTHON).exists():
        parts = [bundle / p['name'] for p in json.loads((bundle / 'MANIFEST.json').read_text())['parts']]
        subprocess.run(f'cat {shlex.join(map(str, parts))} | tar -x -C /', shell=True, check=True)
    if not Path('/opt/cuda-13.0/bin/nvcc').exists():
        subprocess.run(['tar', '-x', '-C', '/opt', '-f', str(cuda / 'cuda.tar.000')], check=True)


def _env():
    home = '/opt/cuda-13.0'
    link = Path(home, 'lib64/libcuda.so')
    if not link.exists():
        found = [p for d in ('/usr/local/nvidia/lib64', '/usr/local/nvidia/lib', '/usr/lib/x86_64-linux-gnu')
                 for p in sorted(Path(d).glob('libcuda.so*')) if p.is_file()]
        link.symlink_to(found[0].resolve())
    cxx = next(c for c in ('g++-15', 'g++-14', 'g++-13', 'g++-12', 'g++-11', 'g++') if shutil.which(c))
    dirs = ('huggingface', 'torch', 'torchinductor', 'triton', 'flashinfer', 'cuda', 'sglang/jit')
    for d in dirs:
        Path(CACHE, d).mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}
    env.update(
        PYTHONNOUSERSITE='1', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1',
        PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True', CUDA_HOME=home, CUDACXX=f'{home}/bin/nvcc',
        PATH=f"{home}/bin:/opt/sglang/bin:{env.get('PATH', '')}",
        LD_LIBRARY_PATH=f"{home}/lib64:{home}/lib:{env.get('LD_LIBRARY_PATH', '')}",
        CC=cxx.replace('g++', 'gcc'), CXX=cxx, CUDAHOSTCXX=cxx, TORCH_CUDA_ARCH_LIST='12.0',
        HF_HOME=f'{CACHE}/huggingface', XDG_CACHE_HOME=CACHE, TORCH_HOME=f'{CACHE}/torch',
        CUDA_CACHE_PATH=f'{CACHE}/cuda', TORCHINDUCTOR_CACHE_DIR=f'{CACHE}/torchinductor',
        TRITON_CACHE_DIR=f'{CACHE}/triton', FLASHINFER_WORKSPACE_BASE=f'{CACHE}/flashinfer',
        SGLANG_CACHE_DIR=f'{CACHE}/sglang', SGLANG_JIT_CACHE_DIR=f'{CACHE}/sglang/jit',
        SGLANG_ALLOW_OVERWRITE_LONGER_CONTEXT_LEN='1', TOKENIZERS_PARALLELISM='false',
        OMP_NUM_THREADS='8', MAX_JOBS='8')
    return env


def healthy(port):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2) as r:
            return r.status == 200
    except OSError:
        return False


def start(port=8001, name='qwen4', max_running=16, context=32768, log='/kaggle/working/serve.log', wait_s=2400):
    """Returns (server process, seconds until ready)."""
    began = time.time()
    model = model_dir()
    threading.Thread(target=_precache, args=(model,), daemon=True).start()
    _unpack()
    cmd = [PYTHON, '-m', 'sglang.launch_server', '--model-path', str(model), '--served-model-name', name,
           '--host', '127.0.0.1', '--port', str(port), '--trust-remote-code', '--tp', '1',
           '--qsa-indexer-dtype', 'fp8_e4m3', '--linear-attn-prefill-backend', 'flashinfer',
           '--linear-attn-decode-backend', 'flashinfer', '--mamba-ssm-dtype', 'bfloat16',
           '--speculative-algorithm', 'NEXTN', '--speculative-num-steps', '3', '--speculative-eagle-topk', '1',
           '--speculative-num-draft-tokens', '4', '--reasoning-parser', 'qwen4', '--context-length', str(context),
           '--max-running-requests', str(max_running), '--watchdog-timeout', '1800', '--enable-cache-report']
    print(shlex.join(cmd), flush=True)
    with open(log, 'ab', buffering=0) as f:
        proc = subprocess.Popen(cmd, env=_env(), stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
    while not healthy(port):
        if proc.poll() is not None or time.time() - began > wait_s:
            tail = Path(log).read_bytes()[-6000:].decode(errors='replace')
            raise RuntimeError(f'Qwen4 server did not start (exit code {proc.poll()}):\n{tail}')
        time.sleep(3)
    return proc, time.time() - began
