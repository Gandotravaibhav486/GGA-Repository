"""What was added on 28 Dec 2026, each with a switch of its own, read from the environment. With all three off the agent is as it was before."""
import os

PLAYER = os.environ.get("PARLIAMENT_PLAYER", "1") != "0"      # finding the player: gga_agent/player.py instead of the host's tracker
FAST = os.environ.get("PARLIAMENT_FAST", "1") != "0"          # faster learning
RELAX = os.environ.get("PARLIAMENT_RELAX", "0") == "1"        # the safety check does without the player in mouse games where it never moves; off unless asked for
STATE = dict(player=PLAYER, fast=FAST, relax=RELAX)
