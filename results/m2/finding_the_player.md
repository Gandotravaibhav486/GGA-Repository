# Finding the player in Asteroid Capitalist, Blarglike and Cavebots (29 Dec 2026)

Recordings only; no new answers from Qwen-4. After [movement](movement.md), programs passed the movement check reliably in one of the four public games. The three others looked like one problem and are three:

| Game | What was wrong |
|---|---|
| Asteroid Capitalist | The ship turns, coasts, and comes back after a crash. The tracker compared fixed pictures, lost it, and settled on a rock |
| Blarglike | In most older recordings the robot really does not move: the player ran into a wall, or the run was over. On Qwen-4's inputs of run 4 it moves, and was mostly lost |
| Cavebots | There is no player to find. The mouse gives orders to several robots; what was called the player was a tile or a pop-up |

So Asteroid Capitalist and Blarglike were recorded again on this computer by replaying the inputs of run 4 (1.5 to 2.5 minutes each).

## Fixes, each with a switch, both on

- `PARLIAMENT_COLOUR` (`gga_agent/colours.py`): from the frames in which the player was named, the colours dense in its box and rare elsewhere; on every frame the place where most of them
  come together is the player, at any angle and anywhere on the screen. Used only when more than half of the last six answers agree, and at least two. Otherwise the tracker works as before.
- `PARLIAMENT_STEER` (`gga_agent/parliament.py`): the measured rule may also say that a held key sets the speed at once, moves are judged apart from standing still, and walls allow for a wobbling middle.
  In Asteroid Capitalist it finds 18.3 to 18.7 pixels a frame sideways; the truth is 18.75. Not in the paper.

## Is the right thing followed?

Share of moments with a moving player in which the true one is followed for the whole second the movement check looks at. Answers were simulated: right in 3 of 4 questions, 1.2 s late.
The colour finder was fixed before the held-back recordings were tracked.

| Recording | Before | Now |
|---|---|---|
| Asteroid, run 4 inputs r0 (looked at while building) | 0.38 | 0.93 |
| Blarglike, run 4 inputs r0 (looked at while building) | 0.04 | 0.96 |
| **Asteroid, run 4 inputs r1, held back** | 0.61 | **0.85** |
| **Asteroid, run 4 inputs of the live agent, held back** | 0.62 | **0.98** |
| **Blarglike, run 4 inputs r1, held back** | 0.16 | **0.93** |
| Asteroid, older r6 / fresh, held back | 0.54 / 0.14 | 0.94 / 0.63 |
| Blarglike, older r6, held back | 0.76 | 0.96 |

Eight other games, two held-back recordings each: better in Brick Wall fresh (0.63 to 1.00) and Gem Thruster r6 (0.81 to 0.98), worse in Lane Rush fresh (0.82 to 0.71), else within 0.03;
the player of Drone Turret does not move. The time per frame rises by about 2 ms.

## Do programs pass the movement check?

The check itself is unchanged. Rules are those Qwen-4 wrote in earlier runs, some of them while looking at the wrong thing.

- **Asteroid Capitalist: about half of the time.** With the right ship 1 of 3 windows of the recording used for building and 2 of 4 held-back ones pass. Before, the counts were also 1 of 3 and 2 of 4,
  but two of those three passes were for a program judged on something else: the true ship was the thing judged in 1 of 18 and 0 of 19 moments. Now it is in all but 1 of 320.
- **Blarglike: 1 of 2.** Judged as in play (30 of 90 seconds), the held-back recording passes (before: not); in the other the robot moves in 4 moments and the check needs 8.
- **Cavebots: not changed by this.** Even without asking for a player only 1 of 5 known recordings passes: the programs foresee the robots and pop-ups too badly.
- Other films, movement fix only: 28 of the 60 known recordings pass (27 before) and 11 of 22 others (10 before).

**The aim of 3 of 4 games is still not met with certainty:** Off Line passes, Asteroid Capitalist and Blarglike now can, Cavebots does not.

## Caveats

- Simulated answers. How often Qwen-4 names the ship or the robot rightly in play is not measured here.
- After a crash, while there is no ship, something else is still followed in 0.3 to 0.7 of the frames.
- Few recordings, and the movement check alone. In run 4 programs for Blarglike were refused because every input was worth the same to them, which this does not touch.
- Blarglike and Asteroid Capitalist also ran live for 3 minutes each with a stand-in for Qwen-4: no errors, no late moves. The stand-in's answers are not meant to be good.
- With both switches off, rules, programs and verdicts are those of the commit before (checked on Off Line).
