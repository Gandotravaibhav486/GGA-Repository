# Blarglike with and without the exploring phase (29 Dec 2026)

Private Kaggle kernel gga-parliament-m2-explore, agent code 9c6721e, Qwen4-35B-A3B, internet off, 10 minutes a game, one game each on the same new seed (repeat 6). 0 is doing nothing, 1 is the human reference score.

| | Without exploring | With exploring |
|---|---|---|
| Score | 0.001 | **0.006** |
| Raw score, best of the game | 2 | **6** |
| Moves by the planner | 0 of 2999 | **97 of 2998** |
| First program that passed every check | none | after 261 s |
| Programs offered / accepted | 3 / 0 | 5 / 1 |
| Keys whose single press was measured, first round of rules | 0 | 3 |
| Late decisions | 0 | 15 |

**Reading it:** one game each, so this is a promising sign and no proof. Both scores are far below the human reference.

- **The points came from the exploring itself.** In its 45 s the player took two foods and the exit, and the score went 1, 2, 4, 6. Every later run of that game ended at 1 or 2, like the runs without exploring.
- **The planner moved for the first time in Blarglike, but brought no points.** It was in charge twice, and was stopped both times because its forecasts got worse (error 1.17 and 1.15 widths). 3% of all moves were its own.
- **Without exploring** a program passed the check on the film, but each one offered for play was refused: once because all inputs were worth the same, twice because its forecasts of the last moments were too poor.

## Faults seen

- The grid of squares was never fitted, and the step was taken as 42.5 x 40 px where it is 45.5. So it went for things the tracker had boxed, and part of what it touched was on the way by luck.
- It noted "nothing" for both things it went to: food pays only once the exit is taken, and that is not credited.

The phase stays off by default until it has been repeated on more seeds.
