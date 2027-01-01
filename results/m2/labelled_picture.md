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

Written on 1 Jan 2027. Not started; it waits for the user's go-ahead.

- **Agents:** `h02_off` and `h02_labels`, the same code, exploring and coach off; only the picture differs.
- **Plays:** `canvas_cruiser`, `canvas_td`, `radius_raid`, `g2048`, `zero_volt_x`, `drone_turret`, `space_huggers`, `gap_runner`, seeds 20, 21 and 22 (never used), 10 minutes: 48 games, 24 pairs, about 9 hours. The four held-out games among them were used twice before; only their scores, warnings and counts are read.
- **Clear:** better in at least 18 of 24 pairs (by luck about 1%) and a higher average; with fewer pairs three quarters of them, nothing below 12. Better: tested on more games. Worse or unclear: it stays off.
- **Reported as well:** in how many of the pictures there were names, and the typical reply time. In `g2048` few or no names are expected, so there it should make no difference.
