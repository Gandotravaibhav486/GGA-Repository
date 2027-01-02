# Names on the player's picture (`PARLIAMENT_LABELS`, off by default)

The backup player chooses its moves from a plain screenshot. With this switch it gets the same screenshot with a box and a name on what matters: YOU, enemy, hazard, pickup, goal, helper, projectile (`gga_agent/labels.py`). The places come from the tracker, the names from answers the model already gives about the tracker's boxes, so no question is added. One line in the prompt says that the boxes are not part of the game and may be wrong. Nothing else changes; the planner does not use them.

A name needs at least two answers, 70% of them agreeing. Until then, or when the tracker is late, the plain screenshot goes out.

## Are the names right?

`experiments/labels_check.py`: 14 development games, recordings of 90 s, with Qwen's saved answers about these very recordings (8 or 9 a recording; a real game has many more). No score is involved.

| Recordings | YOU on the player | Other names right | Things that got their name |
|---|---|---|---|
| `r0`, used to build it | 227 of 227 | 1540 of 1562 (99%) | 1520 of 8309 (18%) |
| `r1`, never used to choose a setting | 173 of 175 (99%) | 1610 of 1676 (96%) | 1604 of 8638 (19%) |

- Weak spots: Blarglike (about a third of the few names wrong in `r0`), Coil Snake in `r1` (the snake called a hazard), and no names at all in board games such as 2048.
- **A mistake on the way:** the first check used answers given about other recordings of the same games. Their box numbers did not fit, so those numbers (36% right in Asteroid Capitalist) say nothing.

## The test, rule written before any score

Written on 1 Jan 2027, before the run. Played on 2 Jan 2027; the result is below.

- **Agents:** `h02_off` and `h02_labels`, the same code, exploring and coach off; only the picture differs.
- **Plays:** `canvas_cruiser`, `canvas_td`, `radius_raid`, `g2048`, `zero_volt_x`, `drone_turret`, `space_huggers`, `gap_runner`, seeds 20, 21 and 22 (never used), 10 minutes: 48 games, 24 pairs, about 9 hours. The four held-out games among them were used twice before; only their scores, warnings and counts are read.
- **Clear:** better in at least 18 of 24 pairs (by luck about 1%) and a higher average; with fewer pairs three quarters of them, nothing below 12. Better: tested on more games. Worse or unclear: it stays off.
- **Reported as well:** in how many of the pictures there were names, and the typical reply time. In `g2048` few or no names are expected, so there it should make no difference.

## Result: no clear winner, the switch stays off

Private Kaggle run `gga-labels-1`, 2 Jan 2027, Qwen4-35B-A3B, 48 of 48 games finished, no warnings.

| Game | Seed | H02, exploring off | H02 with names on the picture, exploring off |
|---|---|---|---|
| canvas_cruiser | 20 | 0.379 | 0.280 |
| canvas_cruiser | 21 | 0.266 | 0.280 |
| canvas_cruiser | 22 | 0.363 | 0.395 |
| canvas_td | 20 | 0.036 | 0.108 |
| canvas_td | 21 | 0.526 | 0.528 |
| canvas_td | 22 | 0.346 | 0.020 |
| drone_turret | 20 | 0.212 | 0.350 |
| drone_turret | 21 | 0.260 | 0.287 |
| drone_turret | 22 | 0.328 | 0.326 |
| g2048 | 20 | 0.291 | 0.276 |
| g2048 | 21 | 0.281 | 0.241 |
| g2048 | 22 | 0.329 | 0.309 |
| gap_runner | 20 | 0.082 | 0.098 |
| gap_runner | 21 | 0.061 | 0.073 |
| gap_runner | 22 | 0.078 | 0.071 |
| radius_raid | 20 | 0.030 | 0.008 |
| radius_raid | 21 | 0.022 | 0.021 |
| radius_raid | 22 | 0.012 | 0.010 |
| space_huggers | 20 | 0.026 | 0.028 |
| space_huggers | 21 | 0.034 | 0.038 |
| space_huggers | 22 | 0.016 | 0.016 |
| zero_volt_x | 20 | 0.003 | 0.050 |
| zero_volt_x | 21 | 0.100 | 0.050 |
| zero_volt_x | 22 | 0.050 | 0.006 |
| **Average** | | **0.172** | **0.161** |

Names on the picture against the plain picture: difference -0.011 (90% interval -0.046 to +0.016); better in 11, worse in 12, equal in 1 of 24 pairs; 18 were needed. The planner made 8.7% of the moves with names and 8.8% without, so nearly all of this is the backup player.

**The player rarely saw names.** Only 30% of its 13,540 pictures had any; 46% had nothing named with enough agreement, and for 24% the tracker was late and the plain picture went out. No errors.

| Game | With names | Nothing named | Tracker late | Plain, average | Names, average |
|---|---|---|---|---|---|
| canvas_cruiser | 5% | 37% | 58% | 0.336 | 0.318 |
| canvas_td | 26% | 74% | 0% | 0.303 | 0.219 |
| drone_turret | 81% | 4% | 15% | 0.267 | 0.321 |
| g2048 | 0% | 98% | 2% | 0.300 | 0.276 |
| gap_runner | 79% | 21% | 0% | 0.074 | 0.080 |
| radius_raid | 44% | 56% | 0% | 0.021 | 0.013 |
| space_huggers | 1% | 20% | 79% | 0.025 | 0.027 |
| zero_volt_x | 23% | 15% | 63% | 0.051 | 0.036 |

- The run tests the switch as built, not names on every picture. Where most pictures had names (`drone_turret`, `gap_runner`) the average was higher and 4 of 6 pairs were better. This was seen after the scores, is far too few pairs, and in `drone_turret` the planner made most of the moves: a clue, not a result.
- `g2048` never had a name, yet its pairs differ by 0.015 to 0.040: differences of that size are chance.
- Typical reply time: 0.57 s with names, 0.44 s without. The cause was not looked into.
- Six saved pictures of `canvas_td`, `drone_turret` and `gap_runner` were looked at: the names were right, except one `helper` box around an empty area in `canvas_td`. No picture of a held-out game was looked at.
