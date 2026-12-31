# Does the coach help H02 when exploring is on?

Kaggle run `gga-coach-explore-1`, 31 Dec 2026, real Qwen-4, 48 games of 10 minutes. The rule was written before any score: [three_way_plan.md](three_way_plan.md), "Second run".

**Answer: no clear effect.** The coach stays off with exploring.

- Almost the whole gap in the average comes from `canvas_cruiser` (0.303 without, 0.190 with the coach); without that game the two are level.
- The coach itself worked: no game had a failed coach, it wrote 10 to 30 strategies a game.
- `canvas_td` has no exploring (no keys for moving), so there the pair compares the coach alone. Two of its games were drawn slower than real time, one in each version.

| Game | Seed | H02, exploring on | H02 with the coach, exploring on |
|---|---|---|---|
| canvas_cruiser | 17 | 0.400 | 0.170 |
| canvas_cruiser | 18 | 0.199 | 0.200 |
| canvas_cruiser | 19 | 0.311 | 0.200 |
| canvas_td | 17 | 0.634 | 0.424 |
| canvas_td | 18 | 0.586 | 0.700 |
| canvas_td | 19 | 0.586 | 0.476 |
| drone_turret | 17 | 0.034 | 0.032 |
| drone_turret | 18 | 0.034 | 0.036 |
| drone_turret | 19 | 0.058 | 0.182 |
| g2048 | 17 | 0.376 | 0.346 |
| g2048 | 18 | 0.344 | 0.308 |
| g2048 | 19 | 0.295 | 0.355 |
| gap_runner | 17 | 0.076 | 0.067 |
| gap_runner | 18 | 0.104 | 0.076 |
| gap_runner | 19 | 0.127 | 0.163 |
| radius_raid | 17 | 0.029 | 0.024 |
| radius_raid | 18 | 0.008 | 0.024 |
| radius_raid | 19 | 0.013 | 0.015 |
| space_huggers | 17 | 0.000 | 0.000 |
| space_huggers | 18 | 0.000 | 0.002 |
| space_huggers | 19 | 0.000 | 0.006 |
| zero_volt_x | 17 | 0.010 | 0.050 |
| zero_volt_x | 18 | 0.007 | 0.004 |
| zero_volt_x | 19 | 0.009 | 0.055 |
| **Average** | | **0.177** | **0.163** |

- **H02 with the coach, exploring on against H02, exploring on: no clear winner.** Difference -0.014 (90% interval -0.052 to +0.018); better in 12, worse in 11 of 24 pairs, 18 needed.
- **H02 may be submitted again:** not decided here, H08 did not play.

| Agent | Planner's share of moves | Model replies a game | Typical reply time |
|---|---|---|---|
| H02, exploring on | 1.0% | 624 | 0.53 s |
| H02 with the coach, exploring on | 6.8% | 554 | 0.62 s |

Warnings: canvas_td seed 17, H02, exploring on: rendered at 0.86x; canvas_td seed 18, H02 with the coach, exploring on: rendered at 0.887x.
Left out, not finished by all: none.
