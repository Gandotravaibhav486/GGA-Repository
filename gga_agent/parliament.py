"""PoE-World's learner (arXiv 2505.10819) on what a pixel tracker saw in a GGA game.

As in the paper: the model writes many small rules, each about one kind of thing; every rule is an expert that gives a distribution over the
next velocity; the prediction is their weighted product; weights are fitted by L-BFGS on the likelihood; experts at or below 0.01 are dropped;
and the model is asked again only about transitions that the product explains badly.

Different from the paper: things come from a tracker, not from game memory; velocities are pixels per frame in a mixture with a uniform floor;
there are no hard constraints and no rules that create things. What ends a run and what scores is written by the host project's own second step,
and, when something runs out, by a rule fitted to its readings (gga_agent/ends.py).

write() has the interface of the host project's sim/writer.py: only who writes the movement program changes, so the checks, the planner and
the fallback stay the same. The host project (packages sim, agents, perception, bench) is not part of this repository."""
import ast
import math
import re
import textwrap
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.optimize import minimize
from sim import brief, validator as V, writer
from sim.join import join
from sim.planner import controls
from sim.sandbox import check, run

from gga_agent import ends
from gga_agent.switches import FAST, RELAX

SURPRISE, PRUNE, L1 = 0.2, 0.01, 0.01      # nats worse than a perfect expert; lowest weight kept (paper); weight penalty
WIDTH, FLOOR, REACH, BIN = 0.75, 0.02, 60, 0.5     # an expert's spread in px/frame, its uniform share, largest speed, grid of speeds
GAIN, TUNE_S, WAIT_S = 0.02, 8, 60          # drop in surprise that makes a kind worth a third round; seconds for the search of numbers; longest wait for the reasoned events
GROUPS, SAMPLES, KEEP, REPLIES = 6, 700, 5, 2      # kinds of moving things, transitions per kind, experts kept per kind, replies per question
GRID = np.arange(-REACH, REACH + BIN, BIN)
Z = float(np.exp(-np.abs(GRID) / WIDTH).sum())
UNIFORM = FLOOR / len(GRID)
NOTES = []                                 # what happened, for the episode's statistics

ASK = """You discover the rules by which things move in a 2D browser game, from what a tracker saw on screen. Write several SMALL rules, each about ONE cause and its effect.

Each rule is one Python function in one ```python block, named rule_ and a few words:

def rule_left_key_moves_left(o, state, keys, mouse):
    if "ArrowLeft" in keys:
        return -6.0, None
    return None, None

It is called for one object o and says that object's velocity in the coming frame (1/20 s): (vx, vy) in pixels per frame, y grows downwards. None for an axis means: this rule has
nothing to say about it now. Rules are combined by learned weights, so a rule must stay silent whenever its cause is absent, and different guesses about the same cause belong in different rules.

o and every object has: id, kind, x, y (CENTRE), w, h, vx, vy (its true velocity just now). state has: objects, me (the player's object or None), width, height, get(id).
keys is a frozenset such as {"ArrowLeft"}; mouse is None or a tuple x, y, pressed. Available: math, and touches(o, q, pad=2), which says whether two boxes meet.
Rules must be deterministic, fast and self-contained, use numbers measured from the data, and refer to things by kind, position or size, never by id. No imports; no names that begin with an underscore.
"""

HEAD = '''import math

def touches(o, q, pad=2):
    return abs(o.x - q.x) < (o.w + q.w) / 2 + pad and abs(o.y - q.y) < (o.h + q.h) / 2 + pad

def init_extra(history):
    seen, true = {}, {}
    for s in history[-5:]:
        for o in s.objects:
            seen.setdefault(o.id, []).append((o.x, o.y))
    for o in history[-1].objects:
        p = seen[o.id]
        n = len(p) - 1
        true[o.id] = ((p[-1][0] - p[0][0]) / n, (p[-1][1] - p[0][1]) / n) if n else (o.vx, o.vy)
    return {"true": true}

def group_of(o, state):
    return "player" if o.id == state.player else o.kind

def start(state):
    true = state.extra.pop("true", None) if state.extra else None
    if true:
        for o in state.objects:
            if o.id in true:
                o.vx, o.vy = true[o.id]

def rule_keep(o, state, keys, mouse):
    return o.vx, o.vy

def rule_still(o, state, keys, mouse):
    return 0.0, 0.0

def say(rule, o, state, keys, mouse):
    try:
        vx, vy = rule(o, state, keys, mouse)
        good = lambda v: v is not None and -%(reach)s <= v <= %(reach)s
        return (float(vx) if good(vx) else None, float(vy) if good(vy) else None)
    except Exception:
        return None, None

''' % dict(reach=REACH)

VOTE = '''
def vote(said):
    if not said:
        return None
    best, top = said[0][0], -1e18
    if all(abs(m - best) < 0.3 for m, w in said):
        return max(said, key=lambda a: a[1])[0]
    for c, _ in said:
        t = 0.0
        for m, w in said:
            t += w * math.log(%(uniform)r + %(peak)r * math.exp(-abs(c - m) / %(width)r))
        if t > top:
            best, top = c, t
    return best

def step(state, keys, mouse):
    start(state)
    moves = []
    for o in state.objects:
        experts = EXPERTS.get(group_of(o, state))
        if experts is None:
            continue
        xs, ys = [], []
        for rule, w in experts:
            vx, vy = say(rule, o, state, keys, mouse)
            if vx is not None:
                xs.append((vx, w))
            if vy is not None:
                ys.append((vy, w))
        moves.append((o, vote(xs), vote(ys)))
    for o, vx, vy in moves:
        o.vx, o.vy = 0.0 if vx is None else vx, 0.0 if vy is None else vy
        o.x += o.vx
        o.y += o.vy
    return state

def reward(prev, new):
    return 0.0
''' % dict(uniform=UNIFORM, peak=(1 - FLOOR) / Z, width=WIDTH)

# runs every rule of a group for one frame and hands back what it said, as objects: the sandbox returns positions only
PROBE = '''
def step(state, keys, mouse):
    start(state)
    out = []
    for o in state.objects:
        for j, rule in enumerate(PROBED.get(group_of(o, state), ())):
            for axis, v in zip("xy", say(rule, o, state, keys, mouse)):
                if v is not None:
                    out.append(Obj(str(o.id) + ":" + str(j) + ":" + axis, "said", v, 0.0))
    state.objects = out
    return state
'''


def rules_in(text):
    """The rules in a reply, each as the source of a function that builds it, with the helpers and constants of its block."""
    out = []
    for block in re.findall(r"```(?:python|py)?\s*\n(.*?)(?:```|\Z)", text.split("</think>")[-1], re.S):
        try:
            body = ast.parse(textwrap.dedent(block)).body
        except (SyntaxError, ValueError, RecursionError):
            continue
        mine = [n for n in body if isinstance(n, ast.FunctionDef) and n.name.startswith("rule")]
        rest = [n for n in body if n not in mine and isinstance(n, (ast.FunctionDef, ast.Assign, ast.Import)) and getattr(n, "name", "") != "touches"]
        for n in mine:
            src = "\n".join(ast.unparse(m) for m in [*rest, n])
            if check(src + "\ndef init_extra(h): pass\ndef step(s, k, m): pass\n") is None:
                out.append((n.name, src))
    return out


def factory(name, src, i):
    return f"def make_{i}():\n{textwrap.indent(src, '    ')}\n    return {name}\n"


BUILT_IN = [("rule_keep", None), ("rule_still", None)]


def assemble(table, tail, var, weights=None):
    """A program: head, one factory per written rule, the table of rules per group, and a step."""
    made, rows, n = [], [], 0
    for g, rules in table.items():
        row = []
        for j, (name, src) in enumerate(rules):
            if src is None:
                ref = name
            else:
                made.append(factory(name, src, n))
                ref, n = f"make_{n}()", n + 1
            row.append(ref if weights is None else f"({ref}, {round(float(weights[g][j]), 3)})")
        rows.append(f"    {g!r}: [{', '.join(row)}],")
    return HEAD + "\n".join(made) + f"\n{var} = {{\n" + "\n".join(rows) + "\n}\n" + tail


def logp(said, at):
    """log-probability each expert gives the speeds `at`; an expert with nothing to say is the same for every speed."""
    p = UNIFORM + (1 - FLOOR) / Z * np.exp(-np.abs(at - said[..., None]) / WIDTH)
    return np.where(np.isnan(said)[..., None], 0.0, np.log(p))


def fit(said, real):
    """Weights >= 0 that make the seen velocities likely under the product, and the surprise left per transition. said: transitions x axes x experts."""
    n, _, k = said.shape
    grid = logp(said, GRID).reshape(2 * n, k, -1)
    seen = np.stack([logp(said[:, a], real[:, a][:, None, None])[..., 0] for a in (0, 1)], 1).reshape(2 * n, k)

    def parts(w):
        s = np.einsum("nkg,k->ng", grid, w)
        top = s.max(1, keepdims=True)
        e = np.exp(s - top)
        z = e.sum(1, keepdims=True)
        return -(seen @ w) + (top + np.log(z))[:, 0], e / z

    def loss(w):
        nll, p = parts(w)
        return nll.mean() + L1 * w.sum(), (np.einsum("ng,nkg->k", p, grid) - seen.sum(0)) / (2 * n) + L1
    w = minimize(loss, np.full(k, .5), jac=True, method="L-BFGS-B", bounds=[(0, 10)] * k, options=dict(maxiter=60)).x
    return w, parts(w)[0].reshape(n, 2)


class Parliament:
    def __init__(self, ask, info, frames, looks, jpeg):
        self.ask, self.info, self.rules = ask, info, defaultdict(lambda: list(BUILT_IN))
        self.size, self.weights, self.calls = [info["width"], info["height"]], {}, 0
        self.asked, self.gained = defaultdict(int), {}
        self.see(frames, looks, jpeg)

    def see(self, frames, looks, jpeg):
        """The footage to learn from. `frames` must not contain what a program is judged on."""
        self.frames, self.asked, self.gained = frames, defaultdict(int), {}
        text = brief.prompt(self.info, frames, looks)
        self.data = [writer_image(jpeg), {"type": "text", "text": ASK + "\nGAME: " + text.split("\nGAME: ", 1)[-1]}]
        self.at = [{o[0]: o for o in f["o"]} for f in frames]
        found = defaultdict(list)
        for i in range(5, len(frames) - 1):
            if any(f.get("dead") for f in frames[i - 5:i + 2]):
                continue
            for k, o in self.at[i].items():
                q = self.at[i + 1].get(k)
                if q and max(abs(q[2] - o[2]), abs(q[3] - o[3])) <= REACH:
                    found["player" if k == frames[i]["me"] else o[1]].append((i, k, q[2] - o[2], q[3] - o[3]))
        moving = {g: sum(abs(a[2]) + abs(a[3]) > 1 for a in v) for g, v in found.items()}
        some = sorted((g for g in found if moving[g] >= 15), key=lambda g: (g != "player", -moving[g]))[:GROUPS]
        self.samples = {}
        for g in some:                                           # half of them moving, or things at rest would hide the rest
            go, rest = ([a for a in found[g] if (abs(a[2]) + abs(a[3]) > 1) == m] for m in (True, False))
            self.samples[g] = sorted(brief.spread(go, SAMPLES // 2) + brief.spread(rest, SAMPLES // 2))

    def screened(self, g, rules):
        """The new rules that run at all and in time, tried together on a few moments and one by one only if that fails."""
        if not rules or self.said({g: rules}, 8, 3) is not None:
            return rules
        with ThreadPoolExecutor(4) as ex:
            ok = list(ex.map(lambda a: self.said({g: [a]}, 8, 3) is not None, rules))
        return [a for a, good in zip(rules, ok) if good]

    def said(self, table, most=None, seconds=25):
        """What each rule says at each sample: {group: transitions x 2 x rules}, NaN where it is silent; None when the program does not run."""
        starts = sorted({a[0] for g in table for a in self.samples[g]})
        if most:
            starts = brief.spread(starts, most)
        r = run(assemble(table, PROBE, "PROBED"), dict(frames=self.frames, starts=starts, steps=1, back=5, size=self.size), seconds)
        if not r["ok"]:
            return None
        ends, out = dict(zip(starts, r["ends"])), {}
        for g, rules in table.items():
            m = np.full((len(self.samples[g]), 2, len(rules)), np.nan)
            for n, (i, k, *_) in enumerate(self.samples[g]):
                e = ends.get(i) or {}
                for j in range(len(rules)):
                    for a, axis in enumerate("xy"):
                        if (p := e.get(f"{k}:{j}:{axis}")) is not None:
                            m[n, a, j] = p[0]
            out[g] = m
        return out

    def refit(self):
        """Fits the weights of every group and prunes; keeps what each transition's surprise is."""
        self.weights, self.bad, self.guess = {}, {}, {}
        table = {g: self.rules[g] for g in self.samples}
        got = self.said(table) if table else {}
        if got is None:                                          # a rule that ran on a few moments does not on all: without the written ones
            for g in table:
                self.rules[g] = list(BUILT_IN)
            got = self.said({g: self.rules[g] for g in table}) or {}
        for g, m in got.items():
            real = np.array([a[2:] for a in self.samples[g]], float)
            w, _ = fit(m, real)
            order = sorted({0, *[j for j in np.argsort(-w) if w[j] > PRUNE][:KEEP]})      # 0: "keeps its velocity" stays, for when all else is silent
            w, nll = fit(m[:, :, order], real)
            self.rules[g], self.weights[g] = [self.rules[g][j] for j in order], w
            self.bad[g] = nll.sum(1) - 2 * -math.log(UNIFORM + (1 - FLOOR) / Z)

    def cases(self, g, n=8):
        """The transitions of a group that are explained worst, as text: one per moment."""
        out, used = [], []
        for j in np.argsort(-self.bad[g]):
            i, k, vx, vy = self.samples[g][j]
            if self.bad[g][j] < SURPRISE or len(out) == n:
                break
            if any(abs(i - u) < 6 for u in used):
                continue
            used.append(i)
            o = self.at[i][k]
            path = " ".join(f"({brief.r1(p[2])},{brief.r1(p[3])})[{brief.inp(self.frames[t], True)}]" for t in range(i - 5, i + 1) if (p := self.at[t].get(k)))
            out.append(f"t={i} {o[1]} {brief.r1(o[4])}x{brief.r1(o[5])}: {path} -> really moved by ({brief.r1(vx)},{brief.r1(vy)}){brief.touching(self.frames, i, o)}")
        return out

    def propose(self, g, first):
        who = "THE PLAYER (o is the player's object)" if g == "player" else f"things of kind {g} (o is one of them)"
        text = f"\nWrite 4 to 6 rules for {who} and for nothing else."
        if not first:
            old = "\n".join(src for _, src in self.rules[g] if src)
            text += "\n\nRules there are already:\n```\n" + (old or "it keeps its velocity") + "\n```\nThey do not explain these moments (positions with [input held], then the next move):\n" + \
                "\n".join(self.cases(g)) + "\n\nWrite new rules for what causes these, each with one cause. Do not repeat the rules there are."
        self.calls += REPLIES
        return [r for a in self.ask([{"role": "user", "content": self.data + [{"type": "text", "text": text}]}], REPLIES, 2500, .7, False) for r in rules_in(a["text"])]

    def round(self, first=False):
        """Asks about the kinds that are not explained yet, adds the rules and fits again. Returns the program."""
        t, share = time.time(), lambda: {g: round(float((b >= SURPRISE).mean()), 3) for g, b in self.bad.items()}
        if first or not self.weights:
            self.refit()
        before = share()
        todo = [g for g in self.samples if (self.cases(g) and (self.asked[g] < 2 or self.gained.get(g)) if FAST else first or self.cases(g))]
        if FAST and not todo and not first:
            return None                                          # nothing left to ask: the program there is stands
        with ThreadPoolExecutor(GROUPS if FAST else 3) as ex:
            def one(g):
                try:
                    return self.screened(g, [a for a in dict.fromkeys(self.propose(g, not any(s for _, s in self.rules[g]))) if a not in self.rules[g]])
                except Exception as exc:                         # a failed request must not lose the other kinds
                    NOTES.append(dict(error=f"{type(exc).__name__}: {exc}"[:150]))
                    return []
            new = dict(zip(todo, ex.map(one, todo)))
        for g, rules in new.items():
            self.rules[g] = self.rules[g] + rules
        self.refit()
        after = share()
        for g in todo:
            self.asked[g] += 1
            self.gained[g] = self.gained.get(g, False) or before.get(g, 0) - after.get(g, 0) >= GAIN
        NOTES.append(dict(asked=len(todo), proposed=sum(map(len, new.values())), kept={g: sum(s is not None for _, s in self.rules[g]) for g in self.samples},
                          surprised_before=before, surprised=after, s=round(time.time() - t, 1)))
        return self.program()

    def program(self):
        return assemble({g: self.rules[g] for g in self.weights}, VOTE, "EXPERTS", self.weights)


def writer_image(jpeg):
    import base64
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()}}


def steered(frames, info, still=4.0, ahead=20, least=3):
    """The film without its player when that never moves in a game played with the mouse: nothing may be steered there, and a program must not wait to see it move.
    In a game of keys alone there is somebody to steer, so the check of the player stays. This relaxes the safety check, so it is done only when switched on."""
    if not RELAX or not controls("", info["controls"])[1]:
        return frames
    at, moved = [next((o[2:4] for o in f["o"] if o[0] == f["me"]), None) if f["me"] is not None else None for f in frames], 0
    for i in range(0, len(frames) - ahead, 4):
        a, b = at[i], at[i + ahead]
        moved += a is not None and b is not None and frames[i]["me"] == frames[i + ahead]["me"] and abs(a[0] - b[0]) + abs(a[1] - b[1]) >= still
    return frames if moved >= least else [dict(f, me=None) for f in frames]


now = {}                                   # the parliament and the events of the game being played (one process per game)
host_write, host_prompt, host_events_prompt = writer.write, brief.prompt, brief.events_prompt
meter = lambda: None                       # what runs out in this game, when that is known: set by gga_agent/mind.py


def prompt(info, frames, *a, **k):
    return host_prompt(info, ends.without(frames), *a, **k)


def events_prompt(info, frames, *a, **k):
    m = now.get("meter")
    return host_events_prompt(info, ends.without(frames), *a, **k) + (ends.words(m, frames) if m else "")


brief.prompt, brief.events_prompt = prompt, events_prompt


def write(ask, info, frames, looks, jpeg, **more):
    """The host's writer with the movement programs coming from the parliament: its first draft is round one, each repair another round on what is still surprising."""
    old, frames = now.get("parliament"), steered(frames, info)
    p = now["parliament"] = Parliament(ask, info, frames[:len(frames) * 2 // 3], looks, jpeg)
    if old and FAST:                                      # a rewrite starts from the rules there are, weighted anew on the newer film
        p.rules.update({g: list(r) for g, r in old.rules.items()})
    m, own = meter(), {}                                  # own: the model's events() without the meter's rule, by the text with it
    now["meter"] = m if m and any(o[0] == ends.METER for f in frames for o in f["o"]) else None
    rounds, late, repairs, more = [], [], [], dict(more, tune_s=min(TUNE_S, more.get("tune_s", TUNE_S))) if FAST else more
    pool = ThreadPoolExecutor(1)

    def with_meter(got, first):
        """The replies with the rule for what runs out around them, and that rule alone among the first ones."""
        if not now["meter"]:
            return got
        out = []
        for a in got + ([dict(text=f"```python\n{ends.NOTHING}```", tokens=0, seconds=0, finish="stop")] if first else []):
            part = writer.program(a["text"], "def events")
            whole = part and ends.ruled(part, now["meter"])
            if whole:
                whole = writer.program(f"```python\n{whole}```", "def events")
                own[f"```python\n{whole}```"] = f"```python\n{part}```"
            out.append(dict(a, text=f"```python\n{whole}```") if whole else a)
        return out

    def through(messages, n, tokens, temperature, think):
        content = messages[0]["content"]
        text = content if isinstance(content, str) else " ".join(c.get("text", "") for c in content)
        if brief.EVENTS[:60] in text:                   # the second step: what ends a run and what scores
            if think and FAST:                          # reasoning takes most of a minute: it must not hold up the quick repairs, and is weighed with the last of them
                late.append(pool.submit(ask, messages, n, tokens, temperature, think))
                return []
            repairs.append(len(messages) > 1)
            got, messages = [], [dict(a, content=own.get(a["content"], a["content"])) if isinstance(a["content"], str) else a for a in messages]
            for get in [lambda: ask(messages, n, tokens, temperature, think)] + ([lambda: late.pop().result(timeout=WAIT_S)] if late and sum(repairs) == 2 else []):
                try:
                    got = got + get()
                except Exception as exc:                # one failed request must not lose the other
                    NOTES.append(dict(error=f"events: {type(exc).__name__}: {exc}"[:150]))
            return with_meter(got, first=not repairs[-1])
        if think:
            return []
        t = time.time()
        code = p.round(first=not rounds)
        if code is None:
            return []
        rounds.append(code)
        return [dict(text=f"```python\n{code}```", tokens=0, seconds=time.time() - t, finish="stop")]
    r = host_write(through, info, frames, looks, jpeg, **more)
    pool.shutdown(wait=False)
    now["events"] = next((c.get("part") for c in r["log"] if c.get("code") == r["code"]), None)
    NOTES.append(dict(player_check=V.has_player(frames), written=r["score"], constant_velocity=r["cv"], chosen=r["chosen"], trusted=r["trusted"], why=r["why"], rounds=len(rounds), rule_requests=p.calls,
                      with_ends=sum(bool(c.get("part")) and c["score"] is not None for c in r["log"]), seconds=r["seconds"], first_s=r["first_s"], first_trusted_s=r["first_trusted_s"],
                      steps=[(c["stage"], c.get("at_s"), c.get("tokens"), c.get("trusted")) for c in r["log"]], program=r["code"]))
    return r


def repair(ask, info, frames, looks, jpeg, code, size, better=.95):
    """While the game goes on: the same rules weighted anew on the newest film, and one more round on what surprises."""
    p, cut = now.get("parliament"), len(frames) * 2 // 3
    if p is None:
        return None
    frames = steered(frames, info)
    pick, best = V.starts(frames, cut, len(frames)), None
    old = V.judge(code, frames, pick, size)
    if old["score"] is None and old["ok"]:
        return None
    p.see(frames[:cut], looks, jpeg)
    p.refit()
    for make in (p.program, p.round):
        new = make()
        if new is None:
            continue
        new = join(new, now["events"]) if now.get("events") else new
        r = V.judge(new, frames, pick, size) if new else dict(ok=False, score=None)
        if r["ok"] and r["score"] is not None and r["failed"] <= .02 * len(pick) and (best is None or r["score"] < best["score"]):
            best = dict(code=new, score=r["score"], was=old["score"])
    return best if best and (old["score"] is None or best["score"] < better * old["score"]) else None
