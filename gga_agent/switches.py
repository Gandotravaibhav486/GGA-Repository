"""What was added on 28 Dec 2026, each with a switch of its own, read from the environment. With all of them off the agent is as it was before."""
import os

PLAYER = os.environ.get("PARLIAMENT_PLAYER", "1") != "0"      # finding the player: gga_agent/player.py instead of the host's tracker
FAST = os.environ.get("PARLIAMENT_FAST", "1") != "0"          # faster learning
RELAX = os.environ.get("PARLIAMENT_RELAX", "0") == "1"        # the safety check does without the player in mouse games where it never moves; off unless asked for
METER = os.environ.get("PARLIAMENT_METER", "1") != "0"        # programs know how much is left of what ends a run when it is used up: gga_agent/ends.py
REAL = os.environ.get("PARLIAMENT_REAL_ENDS", "1") != "0"     # ends of runs that never happened are taken out: gga_agent/ends.py
REST = os.environ.get("PARLIAMENT_REST", "1") != "0"          # kinds of things without rules keep their speed or stand still, whichever was right before; else all stand still
AHEAD = os.environ.get("PARLIAMENT_AHEAD", "1") != "0"        # rules are chosen by where things are a second later, not by the next frame alone
MEASURE = os.environ.get("PARLIAMENT_MEASURE", "1") != "0"    # one more rule per kind and direction, its numbers (friction, drift, what each key does) measured on the film
COLOUR = os.environ.get("PARLIAMENT_COLOUR", "1") != "0"      # the named player is also looked for by the colours that set it apart: gga_agent/colours.py
STEER = os.environ.get("PARLIAMENT_STEER", "1") != "0"        # a measured rule may say that a held key sets the speed at once, instead of adding to it
TAPS = os.environ.get("PARLIAMENT_TAPS", "1") != "0"          # what a single press of a key sets off is measured, for games of steps: gga_agent/aims.py
GOALS = os.environ.get("PARLIAMENT_GOALS", "0") != "0"        # things whose touch brought points decide between plans that score the same: gga_agent/aims.py. Off: in a game of
                                                              # shooting these were the enemies (results/m2/key_presses.md), and the check that inputs matter then passes on a mistake
EXPLORE = os.environ.get("PARLIAMENT_EXPLORE", "0") != "0"    # the first seconds of play are spent on trying each key and touching things: gga_agent/explore.py. It costs 8 to
                                                              # 45 s of play. Off again since 31 Dec 2026: a gain on the four public games, none on held-out ones (results/m2/exploring_heldout.md)
BADMOVES = os.environ.get("PARLIAMENT_BADMOVES", "0") != "0"  # moves that went badly are remembered, and the model's answers changed by it: gga_agent/badmoves.py. Off until it is shown to help
LESSON = os.environ.get("PARLIAMENT_LESSON", "0") != "0"      # what the exploring found is shown to the model in one marked picture, and its strategy kept: gga_agent/lesson.py. Off until tested
AGAIN = os.environ.get("PARLIAMENT_AGAIN", "0") != "0"        # exploring again, for 20 s, when the best score has stood still for 90 s and no planner is at work. Off until tested
COACH = os.environ.get("PARLIAMENT_COACH", "0") != "0"        # a strategy for the backup player, written anew about every 20 s, never while exploring: gga_agent/coach.py. Off until tested
LABELS = os.environ.get("PARLIAMENT_LABELS", "0") != "0"      # the backup player gets its screenshot with boxes and names on what the tracker follows: gga_agent/labels.py. Off until tested
CATCH = LABELS and os.environ.get("PARLIAMENT_LABELS_CATCH", "1") != "0"    # only with LABELS: when the tracker is a few frames late, its newest boxes are moved on by their speed; else the plain picture goes out
STATE = dict(player=PLAYER, fast=FAST, relax=RELAX, meter=METER, real_ends=REAL, rest=REST, ahead=AHEAD, measure=MEASURE, colour=COLOUR, steer=STEER, taps=TAPS, goals=GOALS, explore=EXPLORE, badmoves=BADMOVES, lesson=LESSON, again=AGAIN, coach=COACH, labels=LABELS, labels_catch=CATCH)
