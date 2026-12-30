# Memory of bad moves: no gain in local games

`gga_agent/badmoves.py`, **off by default** (`PARLIAMENT_BADMOVES=1`). Local games only, with a stand-in for Qwen-4: no Kaggle run.

Every 0.6 s of play is one try: what was held, where the player was, what came at it, and what followed (points, the end of the run, or no answer). From that the model's answers are changed while a run is played:

- An input that does nothing is left out. If the pointer does nothing and the player is known, "point there" becomes the key that goes there.
- A key that did clearly worse than another in the same situation is swapped for it.
- The model is told what was found, in one line of its prompt.

## Scores

7 games, 3 plays of 4 minutes each way. 0 is doing nothing, 1 is the reference score.

| Game | Memory off | Memory on |
|---|---|---|
| Off Line | 0.090 | 0.099 |
| Rain Dodge | 0.272 | 0.256 |
| Brick Wall | 0.024 | 0.024 |
| Lane Rush | 0.085 | 0.088 |
| Gap Runner | 0.046 | 0.044 |
| Coil Snake | 0.015 | 0.015 |
| Gem Thruster | 0.006 | 0.007 |
| **Average** | **0.077** | **0.076** |

Difference -0.001, 90% interval -0.009 to +0.006. The planner made 10% of the decisions in Gem Thruster without the memory and none in all other games, so this says nothing about the PoE-World rules.

Missed turns in Off Line, from the true positions: 158 of 210 (75%) without, 165 of 216 (76%) with.

## What works and what does not

- **Works:** finding useless inputs. The pointer was found useless in all 7 games, and Space in the 3 of them where it was pressed often enough and does nothing in play. No other key was named useless.
- **Does not work yet:** learning which key is better where. It swapped few keys, and those swaps did not raise the score. Four minutes hold about 300 tries, spread over many situations.
- On made-up games: 1.6% of answers swapped when there is nothing to learn, and 11% fewer runs ended (881 against 988) when dodging can be learned.

**A mistake found on the way.** The first version left out Up and Down in Lane Rush, where they set the speed: only the player's own movement was watched. Now a key that the brief gives a job during play is never left out. The table is from after that
fix. Before it, the average with the memory was 0.083, an interval of -0.006 to +0.022 around the difference: no proven gain either. The games without the memory were not played again.

## Limits

- The stand-in answers at random (30% Space, 25% pointer, 15% nothing, 30% arrows) and cannot read, so the line in the prompt is untested. It also points at random places; a model that points at what it wants may gain more from "point there" becoming a key.
- Lane Rush, Gap Runner, Coil Snake and Gem Thruster were not looked at while building. Lane Rush was, for the fix.

## With Qwen-4 on Kaggle: undecided

One private run, Qwen4-35B-A3B, internet off: Off Line, 10 minutes a game, the same two seeds without and with the memory.

| Seed | Score without | Score with | Planner's share, without / with | Answers changed by the memory |
|---|---|---|---|---|
| 10 | 0.064 | 0.104 | 16% / 45% | 8 of 457 |
| 11 | 0.085 | 0.069 | 28% / 31% | 111 of 591 |
| **Average** | **0.074** | **0.086** | 22% / 38% | |

- One better, one worse. In the better game the memory changed 8 answers while the planner made 45% of the moves, so the gain is not shown to come from the memory. Where the memory did act (111 changes) the score was lower.
- Missed turns: 274 of 535 (51%) without, 268 of 699 (38%) with. The number missed is the same; there were more cues, as the player left the line more often. Time on the line was 71% without and 67% with. No improvement is claimed.
- **The part that finds useless inputs never fired.** Space is useless in play and changed the player's movement in only 2 of 45 presses in one game and 12 of 67 in the other. But the player's movement also changed by itself in about 40% of quiet moments, over the limit of 30% at which the memory stops judging. The
  stand-in's games did not show this.
- All changes were an arrow key swapped for nothing.
