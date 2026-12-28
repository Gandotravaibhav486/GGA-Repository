"""The parliament agent: the host project's live agent (baseline, tracker, planner), with its helper process replaced by
gga_agent/mind.py and its tracker by gga_agent/player.py."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1])]
from agents import live                    # noqa: E402
from gga_agent.player import OWN, AskingWatch   # noqa: E402
from gga_agent.switches import PLAYER, STATE    # noqa: E402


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


class Agent(live.Agent):
    def _summary(self):
        return dict(super()._summary(), switches=STATE, player=PLAYER and dict(self.watch.count, identities=self.watch.p.own - OWN))
