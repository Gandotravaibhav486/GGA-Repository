"""A coach for the backup player: about every 20 s the same model looks at a few pictures of play, the score so far and what the last strategy brought, and writes a short
strategy that goes into every later prompt. It presses no key. It has no part in the exploring: while that is on, or has not begun yet, the coach asks nothing and tells nothing.
Every strategy is kept with the score before and after it. Knows no game."""
import json
import re
import threading

from gga_agent.rulelog import TEXT

EVERY, FIRST, SNAP, SHOWN, TRIES = 20, 8, 5, 3, 5      # seconds between questions, of play before the first, between pictures; pictures sent; failed answers in a row before it gives up
ASK = """You coach a fast player in a browser game that neither of you has seen before. The player sees one picture at a time and reads your strategy before each move.
The pictures are of the last seconds, oldest first; the last one is now.

Brief: {description}
Controls: {controls}
Time left: {left:.0f} s
{facts}
Work out what brings points as the brief counts them, what ends a run or costs lives, and what the player should do next. If the last strategy brought nothing, change it; if it brought points, keep what worked.
Answer with ONE JSON object and nothing else:
{{"learned":"at most 30 words: what brings points, what is dangerous, what each control does; only what was seen, guesses end with ?","strategy":"at most 40 words: what to do now, in order, and when to change. Name things by colour, shape and place"}}"""


class Coach:
    def __init__(self, say):
        self.say, self.lock = say, threading.Lock()            # say(jpegs, text, tokens) -> the model's reply
        self.pictures, self.plans, self.quiet, self.busy = [], [], True, False
        self.since, self.asked_at, self.asked, self.failed, self.row, self.dropped, self.why = None, None, 0, 0, 0, 0, None
        self.score, self.best, self.ends, self.playing, self.read_at = None, None, 0, False, None
        self.turn = 0                                          # goes up when the exploring takes over: an answer to an older question is not used

    def step(self, obs, reading, exploring, planner, past, found=""):
        """Once per decision; returns at once. reading: (frame, score, whether it is play) or None; exploring: it is on or has not begun; planner: it has the move."""
        t = obs.elapsed_s
        if reading and reading[0] != self.read_at:
            self.read_at = reading[0]
            if self.playing and not reading[2]:
                self.ends += 1
            self.playing = bool(reading[2])
            if self.playing and reading[1] is not None:
                self.score = reading[1]
                self.best = self.score if self.best is None else max(self.best, self.score)
        if exploring:
            with self.lock:
                self.turn += not self.quiet
                self.quiet, self.since, self.pictures = True, None, []
            return
        if self.quiet:
            with self.lock:
                self.quiet, self.since = False, t
        if self.playing and (not self.pictures or t - self.pictures[-1][0] >= SNAP):
            self.pictures = (self.pictures + [(t, obs.image)])[-SHOWN:]
        if planner or self.busy or self.row >= TRIES or not self.playing or not self.pictures or t - self.since < FIRST or self.asked_at is not None and t - self.asked_at < EVERY:
            return
        self.busy, self.asked_at, self.asked = True, t, self.asked + 1
        text = ASK.format(description=obs.info["description"], controls=obs.info["controls"], left=obs.info["remaining_s"], facts=self.facts(t, past, found))
        pictures = [p for at, p in self.pictures if at < t] + [obs.image]
        threading.Thread(target=self._ask, args=(pictures[-SHOWN:], text, t, self.turn, dict(score=self.score, best=self.best, ends=self.ends)), daemon=True).start()

    def facts(self, t, past, found):
        out = [f"Score now: {self.score if self.score is not None else 'not readable'}; best so far: {self.best if self.best is not None else 'not known'}; runs that ended: {self.ends}"]
        with self.lock:
            last = self.plans[-1] if self.plans else None
        if last:
            out.append(f"What you had learned: {last['learned'] or 'nothing'}")
            out.append(f"Your last strategy, {t - last['t']:.0f} s ago, at score {last['score']} and after {last['ends']} ended runs: {last['strategy']}")
        if found:
            out.append(f"Found by trying: {found}")
        if past:
            out.append("The player's last actions, newest last:\n" + "\n".join(p[:160] for p in past[-6:]))
        return "\n".join(out)

    def _ask(self, pictures, text, t, turn, was):
        try:
            plan = self.read(self.say(pictures, text, 300))
            with self.lock:
                if turn != self.turn or self.quiet:            # the exploring began meanwhile
                    self.dropped += 1
                else:
                    self.plans.append(dict(plan, t=round(t, 1), **was))
            self.row = 0
        except Exception as exc:
            self.failed, self.row, self.why = self.failed + 1, self.row + 1, f"{type(exc).__name__}: {exc}"[:160]
        finally:
            self.busy = False

    @staticmethod
    def read(reply):
        found = re.search(r"\{.*\}", reply.split("</think>")[-1], re.S)
        d = json.loads(found[0]) if found else None
        if not isinstance(d, dict) or not isinstance(d.get("strategy"), str) or not d["strategy"].strip():
            raise ValueError("no strategy")
        clean = lambda v: " ".join(v.split())[:300] if isinstance(v, str) else ""
        return dict(strategy=clean(d["strategy"]), learned=clean(d.get("learned")))

    def notes(self):
        """For the backup player's prompt; nothing while the exploring is on."""
        with self.lock:
            p = self.plans[-1] if self.plans and not self.quiet else None
        return "" if not p else f"{p['learned'] + '; ' if p['learned'] else ''}plan: {p['strategy']}"

    def summary(self):
        """Each strategy with the score and the number of ended runs when it was asked for, and when the next one was."""
        with self.lock:
            plans = [dict(p) for p in self.plans]
        after = plans[1:] + [dict(t=None, score=self.score, best=self.best, ends=self.ends)]
        plans = [dict({k: v for k, v in p.items() if TEXT or k not in ("strategy", "learned")}, score_after=n["score"], best_after=n["best"], ended=n["ends"] - p["ends"]) for p, n in zip(plans, after)]
        return dict(asked=self.asked, failed=self.failed, why=self.why, dropped=self.dropped, plans=plans)
