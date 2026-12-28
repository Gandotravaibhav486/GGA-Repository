"""The background half of the parliament agent: the host project's agents/mind.py with the movement program written by gga_agent/parliament.py."""
import os
import signal
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1])]
from agents import mind                    # noqa: E402
from gga_agent import ends, parliament     # noqa: E402
from gga_agent.switches import METER, REAL  # noqa: E402

mind.writer.write, mind.repair = parliament.write, parliament.repair
host_state = mind.Mind.state
if METER or REAL:
    mind.Referee = ends.reading(mind.Referee, mind.llm.chat, METER, REAL)
    parliament.meter = lambda: MINDS[-1].referee.meter if MINDS else None
MINDS, host_init = [], mind.Mind.__init__


def init(self, *a, **k):
    MINDS[:] = [self]                      # one per process; before the host starts its thread
    host_init(self, *a, **k)


def state(self):
    """The host's state plus what the parliament did; of the programs only the newest."""
    notes = parliament.NOTES[-40:]
    last = max((i for i, n in enumerate(notes) if n.get("program")), default=-1)
    more = dict(level=self.referee.level(), ends=self.referee.found()) if METER or REAL else {}
    return dict(host_state(self), **more, parliament=[n if i == last else {k: v for k, v in n.items() if k != "program"} for i, n in enumerate(notes)])


mind.Mind.state, mind.Mind.__init__ = state, init

if __name__ == "__main__":
    try:
        mind.main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.stderr.flush()
    finally:
        if os.getpgrp() == os.getpid():
            os.killpg(0, signal.SIGKILL)
        os._exit(0)
