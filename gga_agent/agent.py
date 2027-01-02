"""The parliament agent: the host project's live agent (baseline, tracker, planner), with its helper process replaced by
gga_agent/mind.py and its tracker by gga_agent/player.py."""
import io
import re
import sys
import threading
from collections import deque
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1])]
from agents import live                    # noqa: E402
from gga_agent.player import OWN, AskingWatch   # noqa: E402
from gga_agent.ends import carry            # noqa: E402
from gga_agent.explore import FLAT_S, FPS, IDLE, SHARE, Explorer   # noqa: E402
from gga_agent.lesson import Lesson, found       # noqa: E402
from gga_agent.coach import Coach         # noqa: E402
from gga_agent.badmoves import Memory, jobs    # noqa: E402
from gga_agent.labels import Labels, Naming, small as thumb       # noqa: E402
from gga_agent.switches import AGAIN, BADMOVES, CATCH, COACH, EXPLORE, LABELS, LESSON, METER, PLAYER, STATE    # noqa: E402


class Helper(live.Helper):
    def __init__(self, info):
        was, live.__file__ = live.__file__, str(HERE)            # the host starts the mind.py that lies beside this path
        try:
            super().__init__(info)
        finally:
            live.__file__ = was


live.Helper = Helper
if PLAYER:                                  # else the host's own tracker, as before the fix
    live.Watch = AskingWatch


class NamedWatch(AskingWatch):
    def __init__(self, info, memory=None):
        super().__init__(info, memory)
        self.p = Naming(info["width"], info["height"])


if PLAYER and LABELS:
    live.Watch = NamedWatch


class Planner(live.Planner):
    """The host's planner, with what is left of the thing that runs out among the objects it starts from."""
    film = level = staticmethod(lambda: None)

    def submit(self, past, *a, **k):
        level = self.level()
        super().submit(carry(self.film(), level, len(past)) if level else past, *a, **k)


if METER:
    live.Planner = Planner


def small(jpeg, side=640):
    im = Image.open(io.BytesIO(jpeg)).convert("RGB")
    im.thumbnail((side, side))
    out = io.BytesIO()
    im.save(out, "JPEG", quality=85)
    return out.getvalue()


class Told(live.baseline.Agent):
    """The baseline, which is also told what was found out about the controls in this game."""
    notes = staticmethod(lambda: "")
    label = staticmethod(lambda jpeg, at: None)               # -> (picture with names on it, a line about them), or None
    plain = None                                              # the last picture without them

    def _marked(self, jpeg, info, at):
        """The picture with names on it. Whether the screen has changed is still told by the plain one: boxes come and go by themselves."""
        was, self.plain = self.plain, thumb(jpeg)
        still = was is not None and ImageStat.Stat(ImageChops.difference(self.plain, was)).mean[0] < .05
        got = self.label(jpeg, at)
        if got:
            jpeg, info = got[0], dict(info, controls=f"{info['controls']}\n{got[1]}")
        self.thumb = thumb(jpeg) if still else None
        return jpeg, info

    def _think(self, jpeg, info, at, game):
        try:
            if (found := self.notes()):
                info = dict(info, controls=f"{info['controls']}\nFound out in this game: {found}.")
        except Exception:
            pass
        if LABELS:
            jpeg, info = self._marked(jpeg, info, at)
        super()._think(jpeg, info, at, game)


class Agent(live.Agent):
    back_at = 0.0                                             # when the last turn of exploring ended
    explorer, exploring, ask_at, moves, lesson, coach, labels = None, False, 0, None, None, None, None

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if BADMOVES or LESSON or COACH or LABELS:
            self.base = Told()

    def _new_game(self, obs):
        self.explorer, self.exploring, self.ask_at, self.back_at = None, False, 0, 0.0             # the old one must not mark the new film
        self.moves = self.lesson = self.coach = None
        self.best, self.best_at, self.heard_scores = None, 0.0, []
        self.drove = deque()                                     # (when, whether the planner had the move) of the last FLAT_S
        super()._new_game(obs)
        if BADMOVES:
            named = lambda text: live.controls("", re.sub(r"(?i)mouse|pointer|click|cursor", "", text))[0]
            self.moves = Memory(named(obs.info["controls"]), self.size, self.mouse, named=jobs(obs.info["controls"], named))
        if EXPLORE:
            self.tests = []                                      # it tries the controls itself
            keys, _ = live.controls("", re.sub(r"(?i)mouse|pointer|click|cursor", "", obs.info["controls"]))       # the host names no keys when there is a mouse too
            self.explorer = Explorer(keys, self.size, [a.params["key"] for a in self.ways if a.tool == "press_key" and a.params["key"] != "Space"])
            self.explorer.keep = LESSON or AGAIN
            if LESSON:
                self.lesson = Lesson(obs.info, self._say)
        if COACH:
            self.coach = Coach(self._advise)
        if LABELS and PLAYER:
            self.labels, self.base.plain = Labels(), None
            self.base.label = self._label
        if BADMOVES or LESSON or COACH:
            parts = [p for p in (self.moves, self.lesson, self.coach) if p]
            self.base.notes = lambda: "; ".join(t for t in (p.notes() for p in parts if p is not self.coach or not self._explores()) if t)

    @staticmethod
    def _say(jpeg, text, tokens):
        return live.llm.chat([{"role": "user", "content": [live.llm.image_part(jpeg), {"type": "text", "text": text}]}], tokens)

    @staticmethod
    def _advise(jpegs, text, tokens):
        return live.llm.chat([{"role": "user", "content": [*map(live.llm.image_part, map(small, jpegs)), {"type": "text", "text": text}]}], tokens)

    def _label(self, jpeg, at):
        """In the thread that asks the model, which may wait a moment for the tracker: boxes of another moment would lie beside the things."""
        marks = self.labels
        try:
            watch, f = self.watch, round(at * self.watch_info["fps"])
            self.eyes.wait(f, live.LOOK)
            things, behind = watch.p.newest(f) if CATCH else (watch.p.marks.get(f), 0)
            return marks.picture(jpeg, things, self.size, behind)
        except Exception as exc:
            marks.add(errors=1)
            marks.why = f"{type(exc).__name__}: {exc}"[:160]
            return None

    def _explores(self):
        """Whether the exploring is on or has still to begin."""
        return bool(self.explorer and not self.explorer.over)

    def step(self, obs, tools):
        action = super().step(obs, tools)
        if self.coach:                                           # after the move is chosen, and never in the exploring's way
            try:
                e = self.explorer
                known = found(e, {}).replace("YOU", "the player") if e and e.over and (e.step and e.effect or e.player and not str(e.player).startswith("error")) else ""
                self.coach.step(obs, self.mind.state["last"], self._explores(), self.in_charge == "planner", list(self.base.past), known)
            except Exception as exc:
                self.coach.why = f"step: {type(exc).__name__}: {exc}"[:160]
        return action

    def _roles(self):
        return {f"k{k}": v for k, v in dict(self.watch.p.called).items()} if PLAYER else {}

    def _stuck(self, obs):
        """Whether to explore again: the best score has stood still, the planner has hardly played, and there is something left to find. A score nobody can read says nothing."""
        r, t, e = self.mind.state["last"], obs.elapsed_s, self.explorer
        if r and r[2] and r[1] is not None and (not self.heard_scores or r[0] > self.heard_scores[-1][0]):
            self.heard_scores = (self.heard_scores + [(r[0], r[1])])[-3:]
            low = min(v for _, v in self.heard_scores)
            if len(self.heard_scores) == 3 and (self.best is None or low > self.best):       # three readings: one may be wrong
                self.best, self.best_at = low, t
        if not e.over or self.in_charge == "planner" or sum(p for _, p in self.drove) >= IDLE * max(1, len(self.drove)):      # one that may play but does not is no reason to wait
            return False
        length = t + obs.info["remaining_s"]
        return self.best is not None and t - max(self.best_at, self.back_at) >= FLAT_S and e.spent < SHARE * length * FPS and bool(r and r[2]) and e.left()

    def _seen(self, obs):
        e = self.explorer
        self.drove.append((obs.elapsed_s, self.in_charge == "planner"))
        while self.drove[0][0] < obs.elapsed_s - FLAT_S:
            self.drove.popleft()
        if self.moves:
            self.moves.read(self.mind.state["last"])
            self.moves.see([d for d in self.watch.film[-80:] if d["f"] > self.told])
        if e and e.mark and self.watch.film and self.watch.film[-1]["f"] > self.told:
            self.watch.film[-1]["touched"], e.mark = e.mark, None
        r = self.mind.state["last"]
        if e and e.squares and self.watch.film and r and r[2]:        # not of a menu
            new = [d for d in self.watch.film[-80:] if d["f"] > self.told]
            if new and (more := e.view(new[-1], self.watch.pics.get(new[-1]["f"]))):
                for d in new:
                    d["o"] = [*d["o"], *more]
        if e and e.over and not e.player and PLAYER and len(self.watch.film) > 100 and self.watch.film[-1]["f"] >= self.ask_at:
            self.ask_at = self.watch.film[-1]["f"] + 100             # play goes on, and every press in it says more
            threading.Thread(target=self._ask, args=(e, self.watch.film[-1800:], dict(self.watch.pics)), daemon=True).start()
        super()._seen(obs)

    @staticmethod
    def _ask(e, film, pics):
        try:
            e.held_look(film, pics)
        except Exception as exc:
            e.player = f"error: {type(exc).__name__}: {exc}"[:120]

    def _baseline(self, obs, tools, now):
        e = self.explorer
        if e and e.proof and PLAYER:
            self.watch.answers.put(("proof", None, e.proof))
            e.proof = None
        if AGAIN and e and self._stuck(obs):
            e.again()
        if e and self.lesson and e.over and (r := self.mind.state["last"]) and r[2] and now - r[0] < 2 * FPS and self.watch.film:
            self.lesson.start(e, self.watch.film[-600:], self.watch.pics, self._roles())
        if e and not e.over:
            r = self.mind.state["last"]
            if self.exploring and r and not r[2]:
                e.died()
            plan = e.act(self.watch.film[-600:], self.watch.pics, now, obs.elapsed_s, r, self._roles())
            if e.proof and PLAYER:
                self.watch.answers.put(("proof", None, e.proof))
                e.proof = None
            if plan is not None:
                self.exploring = True
                self.count["explored"] = self.count.get("explored", 0) + 1
                return live.steps([[d, k, None] for d, k in plan]) if plan else live.Action("skip")
        if self.exploring:                                       # what the baseline thought of before is out of date
            self.exploring, self.from_s, self.back_at = False, obs.elapsed_s, obs.elapsed_s
        action = super()._baseline(obs, tools, now)
        return self._learned(action, now) if self.moves and "seen_s" in (action.meta or {}) else action

    def _learned(self, action, now):
        """The model's answer, changed where this game has shown it to be useless or bad."""
        try:
            new = self.moves.change(action.tool, action.params)
        except Exception as exc:
            self.count["memory_error"], self.oops_memory = self.count.get("memory_error", 0) + 1, repr(exc)[:200]
            return action
        if new is None:
            return action
        if new[0] == "drop":
            return live.Action("skip")
        if new[0] == "go":
            return live.steps([[new[2], [new[1]], None]])
        _, old, key = new
        if action.tool != "sequence":                            # a single tap, or nothing at all
            return live.steps([[4, [] if key == "none" else [key], None]])
        parts = [dict(s, keys=[k for q in s.get("keys", []) if (k := key if q == old else q) != "none"]) for s in action.params["steps"]]
        if old == "none":
            parts = [dict(parts[0], keys=[key], **({} if parts[0].get("duration_frames") or parts[0].get("duration_ms") else {"duration_ms": 200})), {"keys": [], "duration_ms": 0}]
        return live.Action("sequence", {"steps": parts}, action.meta)

    def _newest(self):
        super()._newest()
        if METER and self.plans:
            self.plans.film, self.plans.level = lambda: self.watch.film, lambda: self.mind.state.get("level")

    def _summary(self):
        return dict(super()._summary(), switches=STATE, badmoves=self.moves and self.moves.summary(), explore=self.explorer and self.explorer.summary(), lesson=self.lesson and self.lesson.summary(), coach=self.coach and self.coach.summary(), labels=self.labels and self.labels.summary(), player=PLAYER and dict(self.watch.count, identities=self.watch.p.own - OWN))
