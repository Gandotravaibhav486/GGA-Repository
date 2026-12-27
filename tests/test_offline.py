import re
import subprocess
import sys

import pytest
from conftest import POE, ROOT

from openai_hf_interface import choose_provider, create_llm, local

GUARD = str(ROOT / 'offline/netguard.py')


def guarded(tmp_path, code):
    script = tmp_path / 'script.py'
    script.write_text(code)
    return subprocess.run([sys.executable, GUARD, str(script)], capture_output=True, text=True)


@pytest.mark.parametrize('code', [
    "import socket; socket.create_connection(('example.com', 80), timeout=3)",
    "import socket; socket.create_connection(('93.184.216.34', 80), timeout=3)",
    "import urllib.request; urllib.request.urlopen('https://example.com', timeout=3)",
    "import httpx; httpx.get('https://example.com', timeout=3)",
    "import tiktoken; tiktoken.get_encoding('o200k_harmony').encode('x')",
])
def test_guard_blocks_other_machines(tmp_path, code):
    r = guarded(tmp_path, code)
    assert r.returncode != 0 and 'NetworkBlocked' in r.stderr, r.stderr[-500:]


def test_guard_allows_this_machine(tmp_path, stub_server):
    url, _ = stub_server
    r = guarded(tmp_path, f"import urllib.request as u; u.urlopen(u.Request('{url}/chat/completions', "
                          "data=b'{\"model\": \"m\"}')); print('ok')")
    assert r.stdout.strip() == 'ok', r.stderr


@pytest.mark.parametrize('url', ['https://api.openai.com/v1', 'https://openrouter.ai/api/v1',
                                 'http://localhost.evil.com/v1', 'http://10.0.0.5/v1', 'not a url'])
def test_only_localhost_addresses(url):
    with pytest.raises(ValueError):
        local.require_local(url)


def test_old_providers_are_gone():
    for provider in ('openai', 'openrouter'):
        with pytest.raises(ValueError):
            choose_provider(provider)


def test_poe_client_asks_the_local_model(stub_server, tmp_path):
    url, seen = stub_server
    choose_provider('local', dict(model='qwen4', base_url=url, max_tokens=321, timeout=30, enable_thinking=False))
    llm = create_llm('qwen4')
    llm.setup_cache('disk', database_path=str(tmp_path / 'c.db'))
    llm.set_default_kwargs({'timeout': 30, 'max_tokens': 321})
    assert llm.prompt(['a', 'b'], temperature=0, seed=1) == ['reply 0', 'reply 0']
    assert llm.prompt(['a'], temperature=0, seed=1) == ['reply 0']      # second time from the cache
    assert len(seen) == 2
    for body in seen:
        assert body['model'] == 'qwen4' and body['max_tokens'] == 321 and body['temperature'] == 0
        assert body['chat_template_kwargs'] == {'enable_thinking': False}


def test_worldcoder_client_asks_the_local_model(stub_server, monkeypatch, tmp_path):
    from sqlalchemy import create_engine
    from baselines.worldcoder.from_world_coder import llm_utils
    url, seen = stub_server
    local.configure(model='qwen4', base_url=url)
    monkeypatch.setitem(llm_utils.ENGINES, 999, create_engine(f'sqlite:///{tmp_path}/w.db'))
    out = llm_utils.LLM(seed=999)([{'role': 'user', 'content': 'hi'}])
    assert out.choices[0].message.content == 'reply 0'
    assert seen[0]['model'] == 'qwen4' and seen[0]['temperature'] == 1.0


def test_no_hosted_model_left_in_the_source():
    bad = re.compile(r'openrouter|api\.openai|get_encoding\(|encoding_for_model|create_llm\(.gpt|googleapis', re.I)
    hits = []
    for path in POE.rglob('*.py'):
        rel = path.relative_to(POE).as_posix()
        if rel.startswith(('OC_Atari/', 'actions_lists/')):
            continue
        hits += [f'{rel}: {line.strip()}' for line in path.read_text().splitlines() if bad.search(line)]
    assert not hits, hits


def test_same_question_at_once_is_asked_once_and_nothing_is_fine(stub_server, tmp_path):
    import asyncio
    from openai_hf_interface import choose_provider, create_llm
    url, seen = stub_server
    choose_provider('local', {'base_url': url})
    llm = create_llm('qwen4')
    llm.setup_cache('disk', database_path=str(tmp_path / 'c.db'))

    async def both():
        return await asyncio.gather(*[llm.aprompt(['same', 'same', 'other'], temperature=0, seed=0) for _ in range(3)])
    for _ in range(2):      # a second event loop, as learning uses one per step
        assert all(len(r) == 3 for r in asyncio.run(both()))
    assert len(seen) == 2 and llm.asking == {}
    assert llm.prompt([]) == [] and asyncio.run(llm.aprompt([])) == []
