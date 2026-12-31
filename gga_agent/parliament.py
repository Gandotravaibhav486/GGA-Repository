"""PoE-World's learner (arXiv 2505.10819) on what a pixel tracker saw in a GGA game.

As in the paper: the model writes many small rules, each about one kind of thing; every rule is an expert that gives a distribution over the
next velocity; the prediction is their weighted product; weights are fitted by L-BFGS on the likelihood; experts at or below 0.01 are dropped;
and the model is asked again only about transitions that the product explains badly.

Different from the paper: things come from a tracker, not from game memory; velocities are pixels per frame in a mixture with a uniform floor;
there are no hard constraints and no rules that create things. What ends a run and what scores is written by the host project's own second step,
and, when something runs out, by a rule fitted to its readings (gga_agent/ends.py).
Rules are also chosen by one-second forecasts, and one rule per kind and direction is measured on the film (AHEAD, MEASURE in switches.py).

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
from sim import brief, events, join as join_module, validator as V, writer
from sim.join import join
from sim.planner import controls
from sim.sandbox import check, run

from gga_agent import aims, ends, rulelog
from gga_agent.switches import AHEAD, FAST, GOALS, MEASURE, STEER, RELAX, REST, TAPS

SURPRISE, PRUNE, L1 = 0.2, 0.01, 0.01      # nats worse than a perfect expert; lowest weight kept (paper); weight penalty
WIDTH, FLOOR, REACH, BIN = 0.75, 0.02, 60, 0.5     # an expert's spread in px/frame, its uniform share, largest speed, grid of speeds
GAIN, TUNE_S, WAIT_S = 0.02, 8, 60          # drop in surprise that makes a kind worth a third round; seconds for the search of numbers; longest wait for the reasoned events
GROUPS, SAMPLES, KEEP, REPLIES = 6, 700, 5, 2      # kinds of moving things, transitions per kind, experts kept per kind, replies per question
AHEAD_S, MOMENTS, POOL, GAINED = 8, 60, 30, 0.02      # choosing rules by one-second forecasts: seconds, moments, rules per kind, widths a change must gain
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
        experts = EXPERTS.get(group_of(o, state)%(others)s)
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
%(tap)s    for o, vx, vy in moves:
        o.vx, o.vy = 0.0 if vx is None else vx, 0.0 if vy is None else vy
        o.x += o.vx
        o.y += o.vy
%(reach)s    return state

def reward(prev, new):
    return %(gain)s
''' % dict(uniform=UNIFORM, peak=(1 - FLOOR) / Z, width=WIDTH, others=", ((rule_keep, 1.0),)" if REST else "",
           tap="    moves = [(o, *taps(state, keys, o, (vx, vy))) if o.id == state.player else (o, vx, vy) for o, vx, vy in moves]\n" if TAPS else "",
           reach="    reach(state)\n" if GOALS else "", gain="nearer(new) - nearer(prev)" if GOALS else "0.0")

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


def rules_in(text, lost=None):
    """The rules in a reply, each as the source of a function that builds it, with the helpers and constants of its block. lost: a list that gets the others and why."""
    out = []
    for block in re.findall(r"```(?:python|py)?\s*\n(.*?)(?:```|\Z)", text.split("</think>")[-1], re.S):
        try:
            body = ast.parse(textwrap.dedent(block)).body
        except (SyntaxError, ValueError, RecursionError):
            if lost is not None:
                lost += [((name, block), "the code does not parse") for name in re.findall(r"def (rule\w*)", block)]
            continue
        mine = [n for n in body if isinstance(n, ast.FunctionDef) and n.name.startswith("rule")]
        rest = [n for n in body if n not in mine and isinstance(n, (ast.FunctionDef, ast.Assign, ast.Import)) and getattr(n, "name", "") != "touches"]
        for n in mine:
            src = "\n".join(ast.unparse(m) for m in [*rest, n])
            if check(src + "\ndef init_extra(h): pass\ndef step(s, k, m): pass\n") is None:
                out.append((n.name, src))
            elif lost is not None:
                lost.append(((n.name, src), "it uses something that is not allowed"))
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


def different(m):
    """Which experts to keep of those that always say the same: the first of each. m: transitions x axes x experts."""
    out = []
    for j in range(m.shape[2]):
        if j < len(BUILT_IN) or not any(np.allclose(m[:, :, i], m[:, :, j], atol=.05, equal_nan=True) for i in out) and not np.isnan(m[:, :, j]).all():
            out.append(j)
    return out


FRICTION, SPAN, OWN_NAME = (0, .5, .7, .8, .9, .95, .98, 1), 10, "rule_measured_"


def measured(frames, at, samples, player):
    """Rules whose numbers come from the film: the next speed is friction x speed + drift + what each held key adds, for x and y apart. For a given friction
    where a thing is SPAN frames later is linear in the rest, so that is fitted by least squares; the worst fifth (bumps, mix-ups) is left out each time.
    Friction and keys are chosen by how well the numbers of one half of the film do on the other.
    The player also stops where it was never seen to get past, if it was there often."""
    rows, walls, slack = [], [(None, None)] * 2, 1.5
    if player:
        way = [at[i][f["me"]] for i, f in enumerate(frames) if not f.get("dead") and f["me"] in at[i]]
        if STEER and way:                                        # the middle of a thing that turns wobbles, also at a wall
            slack = max(slack, .08 * float(np.median([max(o[4:6]) for o in way])))
        for a in (0, 1):
            v = sorted(o[a + 2] for o in way)
            if len(v) >= 100 and v[-3] - v[2] > 40:              # the two outermost are not trusted: the tracker slips
                lo, hi = v[2], v[-3]
                there = [[q for q in v if abs(q - e) <= (2 * slack if STEER else slack)] for e in (lo, hi)]
                walls[a] = tuple((float(np.median(q)) if STEER else e) if len(q) >= 10 else None for q, e in zip(there, (lo, hi)))
    for i, k, *_ in samples:
        if i < 4 or i + SPAN >= len(frames) or any(f.get("dead") for f in frames[i - 4:i + SPAN + 1]):
            continue
        was, here, then = at[i - 4].get(k), at[i][k], at[i + SPAN].get(k)
        if was and then and max(abs(then[2] - here[2]), abs(then[3] - here[3])) < REACH * SPAN / 2:
            rows.append((i, [(here[a] - was[a]) / 4 for a in (2, 3)], [then[a] - here[a] for a in (2, 3)], here[2:4]))
    if len(rows) < 40:
        return []
    held = lambda f: set(f["keys"]) | ({"button"} if f["mouse"] and f["mouse"][2] else set())
    down = [[held(frames[i + j]) for j in range(SPAN)] for i, *_ in rows]
    count = defaultdict(int)
    for h in down:
        for name in set().union(*h):
            count[name] += 1
    names = sorted(n for n, c in count.items() if .03 * len(rows) < c) if player else []
    out = []
    part = np.array([i for i, *_ in rows]) < np.median([i for i, *_ in rows])
    for a, axis in enumerate("xy"):
        speed, go, here = (np.array([r[q][a] for r in rows]) for q in (1, 2, 3))
        free = ~np.any([np.abs(q - e) <= slack for e in walls[a] if e is not None for q in (here, here + go)] or [np.zeros(len(rows), bool)], axis=0)
        free = free if min((free & part).sum(), (free & ~part).sum()) >= 20 else np.ones(len(rows), bool)

        went = (np.abs(go) >= V.STILL) | (np.abs(speed) >= V.STILL / SPAN)
        groups = [went, ~went] if STEER else [np.ones(len(rows), bool)]     # apart: in a thing that mostly stands still the moves would all count as mix-ups

        def off(miss, use):
            return np.mean([np.sort(miss[use & g])[:max(1, int(.8 * (use & g).sum()))].mean() for g in groups if (use & g).sum() >= min(8, use.sum())])

        def solve(c, some, use):
            """(numbers, how far off each case is) for a friction and a choice of keys, fitted on the cases `use`."""
            if isinstance(c, tuple):                             # (friction,): a held key sets the speed at once, friction only counts while none is held
                on = np.array([[[1.0] + [float(n in q) for n in some] for q in h] for h in down])          # case, frame, number
                keep = np.where(on[:, :, 1:].any(2), 0.0, c[0])
                X, y, now, own = np.zeros((len(down), 1 + len(some))), go.astype(float), 0, speed
                for j in range(SPAN):
                    now, own = keep[:, j, None] * now + on[:, j], keep[:, j] * own
                    X, y = X + now, y - own
            else:
                left = np.array([sum(c ** m for m in range(SPAN - j)) for j in range(SPAN)])          # how far a push in frame j has carried by the end
                X = np.array([[left.sum()] + [sum(left[j] for j in range(SPAN) if n in h[j]) for n in some] for h in down])
                y = go - speed * sum(c ** (m + 1) for m in range(SPAN))
            fit_on = use
            for _ in range(3):
                b = np.linalg.solve(X[fit_on].T @ X[fit_on] + 1e-3 * np.eye(X.shape[1]), X[fit_on].T @ y[fit_on])
                miss = np.abs(y - X @ b)
                fit_on = np.any([use & g & (miss <= np.quantile(miss[use & g], .8)) for g in groups if (use & g).any()], axis=0)
            return b, miss

        def tested(c, some):                                     # numbers must hold on the half of the film they were not fitted on
            return (off(solve(c, some, free & part)[1], free & ~part) + off(solve(c, some, free & ~part)[1], free & part)) / 2
        best = min((tested(c, some) + .05 * len(some), c, tuple(some)) for some in ([], names) for c in FRICTION)
        steer = min(((tested((c,), names) + .05 * len(names), (c,), tuple(names)) for c in FRICTION if c), default=None) if STEER and names else None
        def fewer(best):                                         # a key that does nothing, or only comes with another one, is left out
            for n in names:
                some = tuple(q for q in best[2] if q != n)
                if len(some) < len(best[2]):
                    best = min(best, (tested(best[1], some) + .05 * len(some), best[1], some))
            return best
        best = fewer(best)
        if steer:
            best = min(best, fewer(steer), key=lambda b: b[0])
        plain = min((off(np.abs(go - c * SPAN * speed), free), c) for c in (0, 1))
        if best[0] > .9 * plain[0]:
            said = f"{plain[1]} * o.v{axis}"
        else:
            _, c, some = best
            b = solve(c, some, free)[0]
            name = {n: "mouse and mouse[2]" if n == "button" else f"{n!r} in keys" for n in some}
            keeps = c if not isinstance(c, tuple) else f"(0.0 if {' or '.join(f'({name[n]})' for n in some)} else {c[0]})" if some else c[0]
            said = f"{keeps} * o.v{axis} + {b[0] if abs(b[0]) >= .02 else 0:.3f}" + "".join(f" + ({v:.2f} if {name[n]} else 0.0)" for n, v in zip(some, b[1:]))
            if c:                                                # not faster than it was ever seen
                top = 1.1 * max(np.abs(speed).max(), np.abs(go).max() / SPAN)
                said = f"max(-{top:.1f}, min({top:.1f}, {said}))"
        lo, hi = walls[a]
        said = said if hi is None else f"min(max({hi:.1f} - o.{axis}, 0), {said})"
        said = said if lo is None else f"max(min({lo:.1f} - o.{axis}, 0), {said})"
        out.append((OWN_NAME + axis, f"def {OWN_NAME}{axis}(o, state, keys, mouse):\n    return {said + ', None' if a == 0 else 'None, ' + said}"))
    return out


class Parliament:
    def __init__(self, ask, info, frames, looks, jpeg):
        self.ask, self.info, self.rules = ask, info, defaultdict(lambda: list(BUILT_IN))
        self.size, self.weights, self.calls = [info["width"], info["height"]], {}, 0
        self.asked, self.gained, self.spare, self.missed = defaultdict(int), {}, {}, {}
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
        self.moments = brief.spread(V.starts(frames, 0, len(frames)), MOMENTS)
        moving = {g: sum(abs(a[2]) + abs(a[3]) > 1 for a in v) for g, v in found.items()}
        some = sorted((g for g in found if moving[g] >= 15), key=lambda g: (g != "player", -moving[g]))[:GROUPS]
        self.samples = {}
        for g in some:                                           # half of them moving, or things at rest would hide the rest
            go, rest = ([a for a in found[g] if (abs(a[2]) + abs(a[3]) > 1) == m] for m in (True, False))
            self.samples[g] = sorted(brief.spread(go, SAMPLES // 2) + brief.spread(rest, SAMPLES // 2))
        self.tapping, self.taps = False, aims.taps(frames, self.at) if TAPS else None
        self.goals, self.point, self.touched, self.usual = aims.goals(frames, self.at, now.setdefault("sought", {})) if GOALS else ([], 1.0, {}, 0)
        self.measured = {g: measured(frames, self.at, v, g == "player") for g, v in self.samples.items()} if MEASURE else {}
        self.resting = self.at_rest({g: moving[g] / len(v) for g, v in found.items() if g not in self.samples}) if REST else []

    def at_rest(self, kinds):
        """Of the kinds nobody asks about, those better foreseen standing still than keeping their speed; of those never seen for a second, the ones
        that mostly did not move. kinds: {kind: share of frames in which it moved}."""
        ends = [{o[0]: (o[2], o[3]) for o in self.frames[s]["o"]} for s in self.moments]
        by = defaultdict(list)
        for r in V.items(self.frames, self.moments, ends):
            by["player" if r[1] else r[0]].append((min(r[2], 3), min(r[4], 3)))      # still, mean speed of the last 5 frames
        return [g for g, share in kinds.items() if (np.mean([a for a, _ in by[g]]) <= np.mean([b for _, b in by[g]]) if by[g] else share < .5)]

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

    def refit(self, choose=True):
        """Fits the weights of every group and prunes; keeps what each transition's surprise is."""
        self.weights, self.bad, self.guess = {}, {}, {}
        before, why = {g: self.rules[g] + self.spare.get(g, []) for g in self.samples}, {}      # for the record alone, as all that says why
        for g, own in self.measured.items():                     # always those of the newest film
            self.rules[g] = BUILT_IN + own + [r for r in self.rules[g] if r not in BUILT_IN and not r[0].startswith(OWN_NAME)]
        if AHEAD:                                                # rules not in use now may be of use beside new ones, or on newer film
            for g in self.samples:
                self.rules[g] = list(dict.fromkeys(BUILT_IN + self.rules[g] + [r for r in self.spare.get(g, []) if not r[0].startswith(OWN_NAME)]))[:POOL]
        table = {g: self.rules[g] for g in self.samples}
        why.update({(g, r): f"more than {POOL} rules for this kind" for g in before for r in before[g] if r not in table[g]})
        got = self.said(table) if table else {}
        if got is None:                                          # a rule that ran on a few moments does not on all: without the written ones
            why.update({(g, r): "the rules together crashed or were too slow on the whole film" for g in table for r in table[g]})
            for g in table:
                self.rules[g] = list(BUILT_IN)
            got = self.said({g: self.rules[g] for g in table}) or {}
        pool = {}
        for g, m in got.items():
            real = np.array([a[2:] for a in self.samples[g]], float)
            if AHEAD:
                one = different(m)
                why.update({(g, r): "it never says anything" if np.isnan(m[:, :, j]).all() else "it says the same as another rule" for j, r in enumerate(self.rules[g]) if j not in one})
                self.rules[g], m = [self.rules[g][j] for j in one], m[:, :, one]
            pool[g] = self.rules[g], m, real
            w, _ = fit(m, real)
            order = sorted({0, *[j for j in np.argsort(-w) if w[j] > PRUNE][:KEEP]})      # 0: "keeps its velocity" stays, for when all else is silent
            why.update({(g, r): f"weight {PRUNE} or less" if w[j] <= PRUNE else f"not among the {KEEP} heaviest" for j, r in enumerate(self.rules[g]) if j not in order})
            w, nll = fit(m[:, :, order], real)
            self.rules[g], self.weights[g] = [self.rules[g][j] for j in order], w
            self.bad[g] = nll.sum(1) - 2 * -math.log(UNIFORM + (1 - FLOOR) / Z)
        if AHEAD and choose and pool:
            self.tried = {}
            self.look_ahead(pool)
            why.update({(g, r): "the forecast one second ahead is no better with it" for g, rules in self.tried.items() for r in rules})
        if self.taps and choose and "player" in self.weights:
            self.try_taps()
        rulelog.weighed(self.samples, before, self.rules, why, self.weights)

    def try_taps(self):
        """Taps are used when the player is nearer to where it really is a second later with them, beside the rules there are or beside "stands still" alone; in both halves of the film."""
        now, mean = {g: self.rules[g] for g in self.weights}, lambda v: float(np.mean(v[0] + v[1]))
        self.tapping, still = False, ({**now, "player": BUILT_IN[1:]}, {**self.weights, "player": [1.0]})
        was, best = (self.misses(now, self.weights) or {}).get("player"), None
        self.tapping = True
        for rules, weights in ((now, self.weights), still):
            v = (self.misses(rules, weights) or {}).get("player")
            if was and v and mean(v) < mean(was) - GAINED and all(not a or np.mean(a) <= np.mean(b) for a, b in zip(v, was) if b) and (best is None or mean(v) < mean(best[0])):
                best = v, rules, weights
        self.tapping = best is not None
        if best:
            self.rules["player"], self.weights = best[1]["player"], best[2]
            self.missed["player"] = round(mean(best[0]), 3)

    def misses(self, table, weights):
        """Per kind, how far off its things are a second later, in widths: [first half, second half] of the moments; None when the program does not run."""
        r = V.simulate(self.whole(table, weights), self.frames, self.moments, self.size, 12)
        if not r["ok"]:
            return None
        by, mid = defaultdict(lambda: ([], [])), self.moments[len(self.moments) // 2]
        for a in V.items(self.frames, self.moments, r["ends"]):
            if a[7]:
                by["player" if a[1] else a[0]][a[5] >= mid].append(min(a[2], 3))
        return {g: v for g, v in by.items() if len(v[0]) + len(v[1]) >= 8}

    def look_ahead(self, pool):
        """The paper picks rules by the next frame alone. Planning needs the next second, where small errors add up and rules that repeat each other
        push others out. So: from the paper's choice, from "keeps its speed", "stands still" and the measured rules, rules are added and taken out one at a time
        while that brings the things of the kind nearer to where they really are a second later, in both halves of the film. The weights stay those of the likelihood."""
        end, mean = time.time() + AHEAD_S, lambda v: float(np.mean(v[0] + v[1]))
        index = {g: {r: j for j, r in enumerate(p[0])} for g, p in pool.items()}
        now = {g: tuple(index[g][r] for r in self.rules[g]) for g in pool}
        known, seen, first = {}, defaultdict(set), dict(now)

        def weigh(g, js):
            if (g, js) not in known:
                known[g, js] = fit(pool[g][1][:, :, list(js)], pool[g][2])
            return known[g, js][0] if len(js) > 1 else np.ones(1)

        def tried(sets):
            return self.misses({g: [pool[g][0][j] for j in js] for g, js in sets.items()}, {g: weigh(g, js) for g, js in sets.items()})
        best = tried(now)
        if best is None:
            return
        queue = {g: [(index[g][r],) for r in BUILT_IN if r in index[g]] + [own] * (len(own) > 1) for g in now if g in best
                 for own in [tuple(j for r, j in index[g].items() if r[0].startswith(OWN_NAME))]}
        with ThreadPoolExecutor(4) as ex:
            while any(queue.values()) and time.time() < end:
                batch = []
                for _ in range(4):
                    one = {g: q.pop(0) for g, q in queue.items() if q}
                    if one:
                        batch.append(one)
                got = list(ex.map(lambda one: tried({**now, **one}), batch))
                for g in queue:
                    seen[g] |= {frozenset(one[g]) for one in batch if g in one}
                    good = [(mean(m[g]), one[g], m[g]) for one, m in zip(batch, got) if m and g in one and g in m]
                    good = [a for a in good if a[0] < mean(best[g]) - GAINED and all(not v or np.mean(v) < np.mean(u) for v, u in zip(a[2], best[g]) if u)]
                    if good:
                        _, now[g], best[g] = min(good, key=lambda a: a[0])
                        queue[g] = []
                    if not queue[g] and (good or not seen[g, "all"]):
                        seen[g, "all"].add(1)
                        more = [tuple(a for a in now[g] if a != j) for j in now[g] if len(now[g]) > 1] + \
                            [now[g] + (j,) for j in range(len(pool[g][0])) if j not in now[g] and len(now[g]) < KEEP + 1]
                        queue[g] = [a for a in more if frozenset(a) not in seen[g]]
        for g, js in now.items():
            self.weights[g] = weigh(g, js)
            self.bad[g] = known[g, js][1].sum(1) - 2 * -math.log(UNIFORM + (1 - FLOOR) / Z)
            spare = [r for r in pool[g][0] if r not in {pool[g][0][j] for j in js}]
            self.rules[g], self.spare[g] = [pool[g][0][j] for j in js], spare
        self.missed = {g: round(mean(v), 3) for g, v in best.items()}
        self.tried = {g: {pool[g][0][j] for js in [first[g], *seen[g]] for j in js} for g in now}      # for the record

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
        lost = []
        got = [r for a in self.ask([{"role": "user", "content": self.data + [{"type": "text", "text": text}]}], REPLIES, 2500, .7, False) for r in rules_in(a["text"], lost)]
        for r, why in lost:
            rulelog.written(g, [r], why)
        return got

    def round(self, first=False):
        """Asks about the kinds that are not explained yet, adds the rules and fits again. Returns the program."""
        t, share = time.time(), lambda: {g: round(float((b >= SURPRISE).mean()), 3) for g, b in self.bad.items()}
        if first or not self.weights:
            self.refit(choose=False)                             # new rules are about to come
        before = share()
        todo = [g for g in self.samples if (self.cases(g) and (self.asked[g] < 2 or self.gained.get(g)) if FAST else first or self.cases(g))]
        if FAST and not todo and not first:
            return None                                          # nothing left to ask: the program there is stands
        with ThreadPoolExecutor(GROUPS if FAST else 3) as ex:
            def one(g):
                try:
                    new = [a for a in dict.fromkeys(self.propose(g, not any(s and not n.startswith(OWN_NAME) for n, s in self.rules[g]))) if a not in self.rules[g]]
                    good = self.screened(g, new)
                    rulelog.written(g, good)
                    rulelog.written(g, [a for a in new if a not in good], "it crashes or is too slow")
                    return good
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
                          surprised_before=before, surprised=after, **(dict(second_ahead=self.missed) if AHEAD else {}),
                          **(dict(taps=self.taps and dict(self.taps, BLOCKED=len(self.taps["BLOCKED"])), tapping=self.tapping) if TAPS else {}),
                          **(dict(goals=self.goals, touched=self.touched, points_anyway=self.usual) if GOALS else {}), s=round(time.time() - t, 1)))
        return self.program()

    def whole(self, table, weights):
        still = [g for g in self.resting if g not in table]
        tail = VOTE
        if TAPS:
            tail = aims.STEPS + tail
        if GOALS:
            tail = aims.SEEK + tail
        if TAPS or GOALS:
            tail = aims.constants((self.taps if self.tapping else {}) if TAPS else None, self.goals if GOALS else None, self.point) + tail
        return assemble({**table, **{g: BUILT_IN[1:] for g in still}}, tail, "EXPERTS", {**weights, **{g: [1.0] for g in still}})

    def program(self):
        return self.whole({g: self.rules[g] for g in self.weights}, self.weights)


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
host_foresee = events.foresee


def foresee(code, *a, **k):
    """Whether a program foresees ends and points is judged without its goals: a hope is no point."""
    return host_foresee(re.sub(r"(?m)^PULL = .*$", "PULL = '0'", code), *a, **k)


if GOALS:
    events.foresee = foresee
    join_module.GLUE = join_module.GLUE.replace("    return float(", "    try:\n        aim = nearer(new) - nearer(prev)\n    except NameError:\n        aim = 0.0\n    return aim + float(")     # not every movement program has goals
    assert "aim + float(" in join_module.GLUE


def write(ask, info, frames, looks, jpeg, **more):
    """The host's writer with the movement programs coming from the parliament: its first draft is round one, each repair another round on what is still surprising."""
    old, frames = now.get("parliament"), steered(frames, info)
    p = now["parliament"] = Parliament(ask, info, frames[:len(frames) * 2 // 3], looks, jpeg)
    if old and FAST:                                      # a rewrite starts from the rules there are, weighted anew on the newer film
        p.rules.update({g: list(r) for g, r in old.rules.items()})
        p.spare.update(old.spare)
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
    rulelog.add("checked", trusted=r["trusted"], why=r["why"], chosen=r["chosen"], error=r["score"], constant_speed=r["cv"])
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
    good = bool(best and (old["score"] is None or best["score"] < better * old["score"]))
    rulelog.add("repair", better=good, error=best and best["score"], was=old["score"])
    return best if good else None
