# Making programs show which key presses matter

Recordings only: no Kaggle run, no new answers from Qwen-4. In runs 1 to 4 most programs for Blarglike, and some for the other games, were refused because "all inputs are worth the same".

## What was wrong

1. **A press was not understood.** In Blarglike a press moves the robot one square of 45 px, in two frames, some frames later. The rules were about held keys, so in the program the robot hardly answered.
2. **Nothing in the program is worth reaching.** Points come from touching food or the exit, at most twice a minute. In the films looked at the robot never touched either while it was filmed, so nothing shows that they are good.

## What was built (`gga_agent/aims.py`), each with its own switch

| Switch | What it does | Default |
|---|---|---|
| `PARLIAMENT_TAPS` | Measures what one press sets off: how far, after how many frames, and where it was seen to be blocked. Used only if the player is then foreseen better a second ahead, in both halves of the film | on |
| `PARLIAMENT_GOALS` | Kinds of things whose touch was followed by points clearly more often than points come anyway; they decide between plans that score the same | **off** |

The check itself was not changed. Names given by the vision model are not used as goals: in two Blarglike recordings none of the things it called a pickup was one.

## Key presses

| Recording | Player's error a second ahead (widths) | Moments without a choice (refused from 95%) | Movement check |
|---|---|---|---|
| Blarglike, run 4 r0 (used for building) | 1.14 to **0.05** | 95% to **40%** | fails before and after |
| Lane Rush r1 (used for building) | 0.39 to **0.01** | 100% to **90%** | passes before and after |

Lane Rush is not one of the four games; its 90 px lane change was found by the same code.

**Held back: 26 recordings of 11 games. No verdict of the movement check changed, and no more programs pass everything: 5 before, 5 after.** Steps were used in 3 of them, all Lane Rush. There the player
moved after a press only once in the part that is judged (error 0.93 to 0.01), so this is no proof. In Blarglike's four held-back films the robot was not seen moving in the judged part.

The choice that is left is mostly "do not leave the screen". It shows that the keys do something, not that the planner knows where to go.

## Goals: built, tested, switched off

Among the held-back films goals were found in two:

- **Asteroid Capitalist: the enemies.** The ship shoots what comes close, so points follow the touch. The planner would have been drawn into them, and the moments without a choice fell from 90% to 0% on a mistake.
- Off Line: a line, which is where the player lands. Plausible.

One of two is too bad to steer by, and it would have let programs through the check for a wrong reason. It was not tuned on these films. It stays in the code for experiments.

## What still stops Blarglike

- The other things on screen move square by square in ways the rules do not foresee (1.15 widths off; the check wants less than 1).
- The recordings hold almost no evidence of what scores. To get it, the agent has to go and touch things on purpose early in the game, as PoE-World's planner does.

## Checks

- Tests: `aims.py` (new), `switches.py` (29 settings), `moves.py`, `ends.py`, `player.py`, `colours.py`, and `footage.py` for all four games.
- With both switches off, rules, programs and verdicts are those of the commit before (Off Line and Blarglike; the search limited by the clock was off in both versions for this).
- Blarglike and Off Line also ran live for 3 minutes each with a stand-in for Qwen-4: no errors, no late moves. In neither were there enough clean presses to learn a step, so its use in live play is not shown.
- Points on the films come from the game itself, read every 12 frames as in play. In play Qwen-4 reads them, with mistakes. Rules are those Qwen-4 wrote in earlier runs.
