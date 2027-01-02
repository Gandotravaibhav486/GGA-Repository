# Names on the player's picture, second test on a new salt: rule written before the run

Written on 2 Jan 2027, before any score. Not started; it waits for the user's go-ahead.

**Why:** in [the first test](labelled_picture.md) 24 pairs showed no clear difference (-0.011), but only 30% of the pictures had names, and the spread between pairs (0.081) hid anything below about 0.05.

## What is new since the first test

**The tracker was late for 24% of the pictures.** It looks at four frames at a time and the picture waits 0.11 s at most; on Kaggle a look takes longer than that in some games, though it is always done before the next one. So the frame on the screen is not ready, but one or two before it are. Now the boxes of the newest finished frame are used, moved on by the speed of each thing, when it is at most two frames (0.1 s) old (`PARLIAMENT_LABELS_CATCH`, on with the names; `gga_agent/labels.py`). Nothing waits longer.

Recording `r1`, 14 development games, no score involved (`experiments/labels_check.py`):

| Tracker | YOU on the player | Other names right |
|---|---|---|
| On time | 173 of 175 (99%) | 1610 of 1676 (96%) |
| 2 frames late, boxes moved on | 153 of 161 (95%) | 1535 of 1646 (93%) |
| 2 frames late, boxes left where they were | 112 of 161 (70%) | 1219 of 1673 (73%) |
| 3 frames late, moved on | 129 of 160 (81%) | 1518 of 1624 (93%) |

Three frames are too many: in Gap Runner, in the middle of a jump, YOU was on the player in 25% of cases. So two is the limit. This was chosen on `r1`, which is no longer unseen.

**What it cannot mend:** 46% of the pictures had nothing named with enough agreement. In the eight games of the first test the fix alone would bring the share with names from 30% to an estimated 40%. Therefore this test takes other games.

## The test

- **Agents:** `h02_off` and `h02_labels`, the same code, exploring and coach off; only the picture differs.
- **Games (8), chosen by how often they have names, not by scores:** names on at least 40% of the pictures the tracker was on time for; taken from the first test where the game was in it, else from recording `r1`. First test: `drone_turret` (95%), `gap_runner` (79%) and the held-out `zero_volt_x` (61%) and `radius_raid` (44%). Recording: `asteroid_capitalist` (81%), `brick_wall` (70%), `gem_thruster` (51%), `rain_dodge` (49%). Left out for too few names: `canvas_td` (26%; 48% on `r1`), `canvas_cruiser`, `space_huggers`, `g2048`, `lane_rush`, `coil_snake`, `off_line`, `cavebots`, `tile_merge`. That `canvas_td` had by far the widest spread of scores was known when this was written; the 40% line alone leaves it out. Left out because the seed does not change its level: `blarglike`.
- **Seeds:** salt `labels-2`, repeats 0 to 6, never used: 56 pairs, 112 games of 10 minutes. The seed is made from salt, game and repeat, much as the kit's `--salt` does it, and is the same for both agents.
- **Two Kaggle sessions** of 28 pairs, about 10 hours each: repeats 0 to 2 and half of 3, then the other half and 4 to 6. No videos; of held-out games only scores, warnings and counts are read.

## What the scores decide

Judged once, when both parts are in. A single part decides nothing and changes nothing in the second. Script: `experiments/salted.py`.

| Result | Condition | Then |
|---|---|---|
| Names help | the 95% interval of the average difference lies above zero, and more pairs are better than worse | They are switched on for games like these, and tested against H08 before any submission |
| Names hurt | the interval lies below zero, and more pairs are worse than better | The idea is dropped |
| No clear difference | anything else | They stay off, and no more runs are spent on them |

The interval is drawn over the seeds within each of these eight games, each game weighing the same. With fewer than 45 finished pairs nothing is decided. If the spread is as in the first test, a true gain of about 0.03 is found in four of five such tests.

## Limits

- The games are those in which names appear. A gain here would not hold for games where they do not, and says little about the hidden games as a whole; the wider interval, as if other games had been drawn, is reported beside it.
- Six of the eight are development games, on which the names were built. The two held-out games have been used three times before, for other questions and for the first test.
- The other figures reported: pictures with names, of these moved on, late, the planner's share of moves, the number of model replies and the typical reply time.
- **Names cost a few answers.** The picture waits up to 0.11 s for the tracker. In the first test that version gave 564 answers a game against 611. This is part of what is tested, not taken out.
- **A slip:** while looking for the cause of the lateness, one saved record of a `canvas_cruiser` game (held out) was printed, with part of the program written for it. Nothing was built on it, and that game is not in this test.

## Is it ready?

Built from commit `a9f8d3d`; nothing is uploaded or started. To build a part again:

`python notebooks/m2_gga/three_way.py HOST_PROJECT OUT_DIR gga-labels-2-part-1 --labels a9f8d3d --part 1` (and the same with 2)

Rehearsed on 2 Jan 2027 on a Mac, games of 45 s, with a made-up model that calls most things a hazard, so the scores and the names mean nothing. Both parts pass their start-up check, and no errors came up. In part 1 the tracker was slowed by 20 ms a frame on purpose: every picture with names then came from moved boxes, 93% of the pictures in Drone Turret and 64% in Rain Dodge, where 27% were still late. Not yet tried: with Qwen-4 on Kaggle.

## The planner

Before this, late looks were suspected of keeping the planner out as well. That is not so in Canvas Cruiser and Space Huggers: in 23 of 24 earlier games there it never once missed a move for want of a look. In Zero Volt X it did in 3 of 12 games.
