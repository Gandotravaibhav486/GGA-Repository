"""One local, open-weights model server for every LLM call. Nothing here can reach the internet.

The server speaks the OpenAI-compatible protocol (SGLang, vLLM, llama.cpp), so the `openai` package is
only a client library: each address is checked to be this machine before a client is built, and proxy
settings from the environment are ignored.
"""
import ipaddress
import logging
import os
from functools import lru_cache
from urllib.parse import urlparse

import httpx
from openai import AsyncOpenAI, OpenAI

log = logging.getLogger('main')

SETTINGS = {
    'model': 'qwen4',
    'base_url': 'http://127.0.0.1:8001/v1',
    'max_tokens': 4096,
    'timeout': 1800,
    'enable_thinking': False,
    # Path to the model's own `tiktoken.model`, or 'approx' to count 4 characters as a token.
    'tokenizer': os.environ.get('POE_TOKENIZER', 'approx'),
}

# Qwen4's split pattern, from the tokenizer code published with the model (Apache-2.0).
QWEN4_PATTERN = (r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?[\p{L}\p{M}]+|\p{N}"
                 r"| ?[^\s\p{L}\p{M}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+")


def require_local(url):
    host = urlparse(url).hostname
    try:
        local = host == 'localhost' or ipaddress.ip_address(host).is_loopback
    except ValueError:
        local = False
    if not local:
        raise ValueError(f'LLM address {url!r} is not on this machine; only localhost is allowed')
    return url


def configure(**settings):
    unknown = set(settings) - set(SETTINGS)
    if unknown:
        raise ValueError(f'Unknown LLM settings: {sorted(unknown)}')
    if 'base_url' in settings:
        require_local(settings['base_url'])
    SETTINGS.update({k: v for k, v in settings.items() if v is not None})
    _encoding.cache_clear()


def make_client():
    return OpenAI(api_key='local', base_url=require_local(SETTINGS['base_url']), timeout=SETTINGS['timeout'],
                  http_client=httpx.Client(trust_env=False, timeout=SETTINGS['timeout']))


def make_async_client():
    return AsyncOpenAI(api_key='local', base_url=require_local(SETTINGS['base_url']), timeout=SETTINGS['timeout'],
                       http_client=httpx.AsyncClient(trust_env=False, timeout=SETTINGS['timeout']))


def extra_body():
    return {'chat_template_kwargs': {'enable_thinking': bool(SETTINGS['enable_thinking'])}}


def cache_name(model):
    # Saved replies are looked up by model name, so replies written with thinking on get their own name.
    return f'{model}+thinking' if SETTINGS['enable_thinking'] else model


@lru_cache(maxsize=1)
def _encoding(path):
    import tiktoken
    from tiktoken.load import load_tiktoken_bpe
    return tiktoken.Encoding(name=os.path.basename(path), pat_str=QWEN4_PATTERN,
                             mergeable_ranks=load_tiktoken_bpe(path), special_tokens={})


def count_tokens(text):
    path = SETTINGS['tokenizer']
    if path == 'approx':
        return (len(text) + 3) // 4
    if not os.path.isfile(path):
        raise FileNotFoundError(f'Tokenizer file {path!r} not found')
    return len(_encoding(path).encode(text))
