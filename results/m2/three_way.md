# H08 and three versions of H02: no clear winner

Kaggle run `gga-three-way-1`, 31 Dec 2026, real Qwen-4, 64 games of 9 minutes, all finished. The rule was written before any score: [three_way_plan.md](three_way_plan.md).

**By that rule:** no comparison is clear. Exploring stays off, the coach stays off, H08 stays the base because of its leaderboard score. H02 without the coach meets the bar for another submission.

## Looked at after the scores: ideas to test, not findings

- **Held-out games against development games.** H08 averages 0.164 on the four held-out games, the H02 versions 0.059 to 0.083. On the four development games it is 0.178 against 0.290 to 0.302. Two plays of `zero_volt_x` (0.750 and 0.100) make most of H08's held-out lead. The leaderboard, also of unseen games, has H08 ahead too.
- **H02 scores more when its planner plays more.** Both runs together, all H02 versions: `drone_turret` 0.240 on average when the planner made at least a quarter of the moves (4 plays), 0.048 otherwise (8); `g2048` 0.523 (3) against 0.318 (9). The limit of a quarter was chosen after seeing the scores, and good play may let the planner in rather than the other way round. In most other plays it made no move at all.

| Game | Seed | H08 | H02, exploring off | H02, exploring on | H02 with the coach, exploring off |
|---|---|---|---|---|---|
| canvas_cruiser | 17 | 0.080 | 0.200 | 0.400 | 0.243 |
| canvas_cruiser | 18 | 0.186 | 0.199 | 0.200 | 0.164 |
| canvas_td | 17 | 0.524 | 0.526 | 0.582 | 0.380 |
| canvas_td | 18 | 0.492 | 0.608 | 0.558 | 0.532 |
| drone_turret | 17 | 0.054 | 0.073 | 0.345 | 0.032 |
| drone_turret | 18 | 0.063 | 0.088 | 0.095 | 0.336 |
| g2048 | 17 | 0.050 | 0.645 | 0.244 | 0.350 |
| g2048 | 18 | 0.091 | 0.271 | 0.325 | 0.569 |
| gap_runner | 17 | 0.084 | 0.100 | 0.075 | 0.092 |
| gap_runner | 18 | 0.063 | 0.102 | 0.096 | 0.090 |
| radius_raid | 17 | 0.035 | 0.022 | 0.017 | 0.011 |
| radius_raid | 18 | 0.070 | 0.046 | 0.024 | 0.011 |
| space_huggers | 17 | 0.004 | 0.000 | 0.000 | 0.000 |
| space_huggers | 18 | 0.084 | 0.000 | 0.002 | 0.032 |
| zero_volt_x | 17 | 0.750 | 0.007 | 0.010 | 0.006 |
| zero_volt_x | 18 | 0.100 | 0.009 | 0.012 | 0.004 |
| **Average** | | **0.171** | **0.181** | **0.187** | **0.178** |

- **H02, exploring off against H08: no clear winner.** Difference +0.010 (90% interval -0.125 to +0.137); better in 10, worse in 6 of 16 pairs, 12 needed.
- **H02, exploring on against H02, exploring off: no clear winner.** Difference +0.006 (90% interval -0.065 to +0.066); better in 9, worse in 6 of 16 pairs, 12 needed.
- **H02 with the coach, exploring off against H02, exploring off: no clear winner.** Difference -0.003 (90% interval -0.060 to +0.059); better in 4, worse in 11 of 16 pairs, 12 needed.
- **H02, exploring on against H08: no clear winner.** Difference +0.016 (90% interval -0.114 to +0.123); better in 9, worse in 7 of 16 pairs, 12 needed.
- **H02 with the coach, exploring off against H08: no clear winner.** Difference +0.008 (90% interval -0.129 to +0.136); better in 7, worse in 9 of 16 pairs, 12 needed.
- **H02 may be submitted again:** yes, H02, exploring off and H02, exploring on.

| Agent | Planner's share of moves | Model replies a game | Typical reply time |
|---|---|---|---|
| H08 | has none | 1124 | 0.25 s |
| H02, exploring off | 4.2% | 530 | 0.63 s |
| H02, exploring on | 8.5% | 505 | 0.62 s |
| H02 with the coach, exploring off | 7.5% | 534 | 0.53 s |

Warnings: canvas_td seed 17, H02, exploring off: rendered at 0.866x; canvas_td seed 17, H02, exploring on: rendered at 0.866x; canvas_td seed 18, H02, exploring on: rendered at 0.861x.
Left out, not finished by all: none.
