"""The parliament agent: the host project's live agent (baseline, tracker, planner), with its helper process replaced by
gga_agent/mind.py and its tracker by gga_agent/player.py."""
import re
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1])]
from agents import live                    # noqa: E402
from gga_agent.player import OWN, AskingWatch   # noqa: E402
from gga_agent.ends import carry            # noqa: E402
from gga_agent.explore import Explorer   # noqa: E402
from gga_agent.switches import EXPLORE, METER, PLAYER, STATE    # noqa: E402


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


class Planner(live.Planner):
    """The host's planner, with what is left of the thing that runs out among the objects it starts from."""
    film = level = staticmethod(lambda: None)

    def submit(self, past, *a, **k):
        level = self.level()
        super().submit(carry(self.film(), level, len(past)) if level else past, *a, **k)


if METER:
    live.Planner = Planner


class Agent(live.Agent):
    explorer, exploring, ask_at = None, False, 0

    def _new_game(self, obs):
        self.explorer, self.exploring, self.ask_at = None, False, 0              # the old one must not mark the new film
        super()._new_game(obs)
        if EXPLORE:
            self.tests = []                                      # it tries the controls itself
            keys, _ = live.controls("", re.sub(r"(?i)mouse|pointer|click|cursor", "", obs.info["controls"]))       # the host names no keys when there is a mouse too
            self.explorer = Explorer(keys, self.size, [a.params["key"] for a in self.ways if a.tool == "press_key" and a.params["key"] != "Space"])

    def _seen(self, obs):
        e = self.explorer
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
        if e and not e.over:
            r = self.mind.state["last"]
            if self.exploring and r and not r[2]:
                e.died()
            plan = e.act(self.watch.film[-600:], self.watch.pics, now, obs.elapsed_s, r, {f"k{k}": v for k, v in dict(self.watch.p.called).items()} if PLAYER else {})
            if e.proof and PLAYER:
                self.watch.answers.put(("proof", None, e.proof))
                e.proof = None
            if plan is not None:
                self.exploring = True
                self.count["explored"] = self.count.get("explored", 0) + 1
                return live.steps([[d, k, None] for d, k in plan]) if plan else live.Action("skip")
        if self.exploring:                                       # what the baseline thought of before is out of date
            self.exploring, self.from_s = False, obs.elapsed_s
        return super()._baseline(obs, tools, now)

    def _newest(self):
        super()._newest()
        if METER and self.plans:
            self.plans.film, self.plans.level = lambda: self.watch.film, lambda: self.mind.state.get("level")

    def _summary(self):
        return dict(super()._summary(), switches=STATE, explore=self.explorer and self.explorer.summary(), player=PLAYER and dict(self.watch.count, identities=self.watch.p.own - OWN))
