# Finding the player, and faster learning (28 Dec 2026)

Why the planner sat out three of four games: in Blarglike the tracker took a patch of floor for the player; Cavebots is played with the mouse and may have no
player at all, yet programs were refused for not seeing one move; and learning was slow.

**Player** (`gga_agent/player.py`): Qwen-4 names the player every 4 s (every 12 s after the first minute) with the host project's guided tracker; the named
player's picture is then searched for on every frame, and the player keeps one id.

**Relaxed safety check** (off unless switched on): in games played with the mouse, a "player" that never moves does not count as one, and a program is judged on everything
else. On the 28 recordings this applies to Canvas TD, 2048 and one of two of Cavebots; the first two have no player. The Kaggle run gga-parliament-m2-fixes was started
before this switch: there the relaxed check is on, and in its first form, for every game. That form also dropped the check in two Blarglike recordings, where there is a player,
so a Blarglike program accepted in that run needs a second look.

**Switches**, read independently and recorded in every game's statistics (`agent_stats["switches"]`; in the older Kaggle run they are missing):

| Switch | Default | What it does |
|---|---|---|
| `PARLIAMENT_PLAYER` | 1 | Finding and following the player |
| `PARLIAMENT_FAST` | 1 | Faster learning |
| `PARLIAMENT_RELAX` | 0 | The relaxed safety check |

`gga_agent/tests/switches.py` checks all 8 settings and the defaults. With all three off, the learner gave the same rules, programs and verdicts as the code before the fixes
(7c87075) on Off Line and Cavebots with stand-in replies; the search for numbers was left out of that comparison because it stops by the clock.
The Kaggle run has every change on, so it cannot tell their effects apart.

Share of moments with a moving player in which the true player is followed for a full second (what the safety check needs), the tracker alone -> now.
Answers were simulated: the right name in at most 3 of 4 questions, 1.2 s late. True positions may lag the picture by 2 frames.

| Recording | Tuned on | Before | Now |
|---|---|---|---|
| Blarglike, probe30 r0 / r1 | yes | 0.30 / 0.23 | 0.49 / 0.47 |
| Off Line, probe30 r0 | yes | 0.56 | 0.76 |
| Lane Rush, probe30 r0 | yes | 0.56 | 0.68 |
| Asteroid Capitalist, probe30 r0 / r1 | yes | 0.58 / 0.43 | 0.58 / 0.42 |
| Blarglike, r6 | no | 0.22 | 0.67 |
| Off Line, r6 / fresh | no | 0.67 / 0.63 | 0.84 / 0.77 |
| Asteroid Capitalist, r6 / fresh | no | 0.54 / 0.72 | 0.52 / 0.66 |

Asteroid Capitalist is not helped and is slightly worse on the held-out recordings.

**Speed** (`gga_agent/parliament.py`): all kinds of things are asked about at once; a third round only for kinds that improved; a rewrite starts from the rules there are;
the search for numbers takes 8 s instead of 20; reasoning about what ends a run no longer holds up the quick repairs. On recordings with stand-in replies
the whole writing took 41 s instead of 60 (Off Line) and 15 s instead of 30 (Cavebots), with the same error. The time with Qwen-4 is not measured yet.
