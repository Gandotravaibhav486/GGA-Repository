import asyncio
import time
import numpy as np

from . import local
from .base import LLMBase

def choose_provider(provider, llm_config=None):
    """Point every LLM call at the local model server. `local` is the only provider left."""
    if provider != 'local':
        raise ValueError(f'provider={provider!r}: only the local model server is supported')
    local.configure(**dict(llm_config or {}))


async def prompt_openai_single(model, prompt, n, **kwargs):
    ct = 0
    n_retries = 30
    while ct <= n_retries:
        try:
            async with local.make_async_client() as aclient:
                response = await aclient.completions.create(model=model, prompt=prompt, n=n, **kwargs)
            return [x.text for x in response.choices]
        except Exception as e:
            ct += 1
            print(f'Exception occured: {e}')
            print(f'Waiting for {10 * ct} seconds')
            time.sleep(5 * ct)


async def prompt_openai_chat_single(model, messages, n, **kwargs):
    ct = 0
    n_retries = 10
    while ct <= n_retries:
        try:
            async with local.make_async_client() as aclient:
                response = await aclient.chat.completions.create(model=model, messages=messages, n=n,
                                                                 extra_body=local.extra_body(), **kwargs)
            cut = sum(x.finish_reason == 'length' for x in response.choices)
            if cut:
                local.log.warning(f'{cut} LLM replies hit the max_tokens limit')
            return [x.message.content or '' for x in response.choices]
        except Exception as e: 
            ct += 1
            print(f'Exception occured: {e}')
            print(f'Waiting for {10 * ct} seconds')
            await asyncio.sleep(10 * ct)


class OpenAI_LLM(LLMBase):
    def __init__(self, model, prompt_single_func, formatter):
        self.full_model = model
        self.model = model.split('/')[-1]
        self.prompt_single_func = prompt_single_func
        self.info = {
            'input_tokens': 0,
            'output_tokens': 0,
            'calls': 0,
            'actual_input_tokens': 0,
            'actual_output_tokens': 0,
            'actual_calls': 0,
        }
        self.rng = np.random.default_rng(0)
        self.asking = {}
        super().__init__(local.cache_name(self.model), formatter)

    def handle_kwargs(self, kwargs):
        if 'temperature' not in kwargs:
            kwargs['temperature'] = 0
        if 'max_tokens' not in kwargs:
            kwargs['max_tokens'] = local.SETTINGS['max_tokens']
        if 'timeout' not in kwargs:
            kwargs['timeout'] = local.SETTINGS['timeout']

        kwargs = {**kwargs, **self.default_kwargs}

        return kwargs

    def prompt(self, prompts, **kwargs):
        if len(prompts) == 0:       # a reply without the numbered list asked for leaves nothing to ask next
            return []
        kwargs = self.handle_kwargs(kwargs)

        prompts = [self.formatter.format_prompt(prompt) for prompt in prompts]
        outputs = asyncio.run(self._prompt_batcher(prompts, **kwargs))
        outputs, input_tokens, calls, output_tokens = list(zip(*outputs)) 
        # Note that this is quite risky: https://stackoverflow.com/questions/61647815/do-coroutines-require-locks-when-reading-writing-a-shared-resource
        # Without lock, we need to ensure that operations on self.info are always atomic
        self.info['input_tokens'] += self.formatter.tiklen_formatted_prompts(prompts)
        self.info['calls'] += len(prompts)
        self.info['output_tokens'] += self.formatter.tiklen_outputs(outputs)
        self.info['actual_input_tokens'] += sum(input_tokens)
        self.info['actual_calls'] += sum(calls)
        self.info['actual_output_tokens'] += sum(output_tokens)

        return [self.formatter.format_output(output) for output in outputs]

    async def aprompt(self, prompts, **kwargs):
        if len(prompts) == 0:       # a reply without the numbered list asked for leaves nothing to ask next
            return []
        kwargs = self.handle_kwargs(kwargs)

        prompts = [self.formatter.format_prompt(prompt) for prompt in prompts]
        outputs = await self._prompt_batcher(prompts, **kwargs)
        outputs, input_tokens, calls, output_tokens = list(zip(*outputs)) 
        # Note that this is quite risky: https://stackoverflow.com/questions/61647815/do-coroutines-require-locks-when-reading-writing-a-shared-resource
        # Without lock, we need to ensure that operations on self.info are always atomic
        self.info['input_tokens'] += self.formatter.tiklen_formatted_prompts(prompts)
        self.info['calls'] += len(prompts)
        self.info['output_tokens'] += self.formatter.tiklen_outputs(outputs)
        self.info['actual_input_tokens'] += sum(input_tokens)
        self.info['actual_calls'] += sum(calls)
        self.info['actual_output_tokens'] += sum(output_tokens)

        return [self.formatter.format_output(output) for output in outputs]

    def override_formatter(self, formatter):
        self.formatter = formatter

    async def _prompt_batcher(self, prompts, **kwargs):
        all_res = []
        for ind in range(0, len(prompts), 1000): # Batch 1000 requests
            res = await asyncio.gather(*[self._get_prompt_res(prompt, **kwargs) for prompt in prompts[ind:ind+1000]])
            all_res += res
        return all_res

    async def _get_prompt_res(self, prompt, **kwargs):
        # The same question asked twice at once must get one reply. Upstream sent both and saved only the last,
        # so a run could not be repeated from its saved replies.
        loop = asyncio.get_running_loop()
        key = (id(loop), repr(prompt), repr(sorted(kwargs.items(), key=lambda x: x[0])))
        lock, waiting = self.asking.get(key, (None, 0))
        lock = lock or asyncio.Lock()
        self.asking[key] = lock, waiting + 1
        try:
            async with lock:
                return await self._ask(prompt, **kwargs)
        finally:
            lock, waiting = self.asking.pop(key)
            if waiting > 1:
                self.asking[key] = lock, waiting - 1

    async def _ask(self, prompt, **kwargs):
        if 'n' in kwargs:
            n = kwargs['n']
        else:
            n = 1
        cache_res = self.lookup_cache(prompt, **kwargs)
        if cache_res is not None and cache_res[0] is not None and len(cache_res) >= n and len(cache_res[0]) > 0:
            if 'n' in kwargs:
                if len(cache_res) == n:
                    return cache_res, 0, 0, 0
                else:
                    return self.rng.choice(cache_res, n), 0, 0, 0
            else:
                return cache_res[0], 0, 0, 0
        
        if 'n' in kwargs:
            if cache_res is not None and cache_res[0] is not None and len(cache_res[0]) > 0:
                n_existing = len(cache_res)
            else:
                n_existing = 0
        else:
            n_existing = 0

        n_to_prompt = n - n_existing
        
        new_kwargs = kwargs.copy()
        if 'n' in kwargs:
            del new_kwargs['n']
        res = await self.prompt_single_func(self.full_model, prompt, n_to_prompt, **new_kwargs)
        self.update_cache(prompt, n_existing, res, **new_kwargs)
        
        if n_existing > 0:
            res = cache_res + res
        
        return (res if 'n' in kwargs else res[0]), self.formatter.tiklen_formatted_prompts([prompt]), 1, self.formatter.tiklen_outputs(res)

    def get_info(self, cost_per_token=None):
        # A local model has no price; callers may still pass one to get a cost estimate.
        self.info['cost_per_token'] = cost_per_token if cost_per_token is not None else (0, 0)
        self.info['cost'] = self.info['cost_per_token'][0] / 1000 * self.info['input_tokens'] + self.info['cost_per_token'][1] / 1000 * self.info['output_tokens']
        self.info['actual_cost'] = self.info['cost_per_token'][0] / 1000 * self.info['actual_input_tokens'] + self.info['cost_per_token'][1] / 1000 * self.info['actual_output_tokens']
        return self.info