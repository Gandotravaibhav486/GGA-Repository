# Four public GGA games, run 3: new player detection and faster learning (28 Dec 2026)

Kaggle kernel gga-parliament-m2-fixes, code 1504b02, Qwen4-35B-A3B, internet off, 10 minutes a game, 2 repeats. Only the PoE-World agent played again; the baseline and
the live agent are the games of run 1. 0 is doing nothing, 1 is the human reference score.

**Reading it:** the planner, the part that uses the learned rules, moved only in Off Line. In the other three games the PoE-World agent played like the baseline, so their
differences are not an effect of the rules. That includes Cavebots, which makes up three quarters of the average gain.

| Game | Baseline | Live agent (one simulator) | PoE-World rules | Difference, PoE-World rules - baseline |
|---|---|---|---|---|
| Asteroid Capitalist | 0.188 | 0.253 | 0.178 | -0.010 |
| Blarglike | 0.000 | 0.001 | 0.000 | +0.000 |
| Cavebots | 0.352 | 0.485 | 0.526 | +0.174 |
| Off Line | 0.045 | 0.073 | 0.110 | +0.065 |
| **Average** | **0.146** | **0.203** | **0.203** | **+0.057** |

- Live agent (one simulator) against the baseline: +0.057 (90% interval +0.015 to +0.109), 4 games, 8 pairs.
- PoE-World rules against the baseline: +0.057 (90% interval -0.006 to +0.152), 4 games, 8 pairs.

| Game | Repeat | Agent | Score | Raw score | Moves by the planner | Rules proposed / kept | Warnings |
|---|---|---|---|---|---|---|---|
| Asteroid Capitalist | 0 | Baseline | 0.179 | 1030 | 0 of 2999 | - | none |
| Asteroid Capitalist | 1 | Baseline | 0.198 | 1140 | 0 of 2999 | - | none |
| Asteroid Capitalist | 0 | Live agent (one simulator) | 0.278 | 1600 | 0 of 2999 | - | none |
| Asteroid Capitalist | 1 | Live agent (one simulator) | 0.229 | 1320 | 0 of 2999 | - | none |
| Asteroid Capitalist | 0 | PoE-World rules | 0.181 | 1040 | 0 of 2999 | 351 / 19 | none |
| Asteroid Capitalist | 1 | PoE-World rules | 0.175 | 1010 | 0 of 2999 | 232 / 18 | none |
| Blarglike | 0 | Baseline | 0.000 | 1 | 0 of 2999 | - | none |
| Blarglike | 1 | Baseline | 0.000 | 1 | 0 of 2999 | - | none |
| Blarglike | 0 | Live agent (one simulator) | 0.001 | 2 | 0 of 2999 | - | none |
| Blarglike | 1 | Live agent (one simulator) | 0.001 | 2 | 0 of 2999 | - | none |
| Blarglike | 0 | PoE-World rules | 0.000 | 1 | 0 of 2999 | 233 / 19 | none |
| Blarglike | 1 | PoE-World rules | 0.000 | 1 | 0 of 2999 | 256 / 19 | none |
| Cavebots | 0 | Baseline | 0.422 | 253 | 0 of 2999 | - | none |
| Cavebots | 1 | Baseline | 0.282 | 169 | 0 of 2999 | - | none |
| Cavebots | 0 | Live agent (one simulator) | 0.632 | 379 | 0 of 2999 | - | none |
| Cavebots | 1 | Live agent (one simulator) | 0.338 | 203 | 0 of 2999 | - | none |
| Cavebots | 0 | PoE-World rules | 0.397 | 238 | 0 of 2999 | 239 / 18 | none |
| Cavebots | 1 | PoE-World rules | 0.655 | 393 | 0 of 2999 | 234 / 17 | none |
| Off Line | 0 | Baseline | 0.032 | 25 | 0 of 2999 | - | none |
| Off Line | 1 | Baseline | 0.059 | 46 | 0 of 2999 | - | none |
| Off Line | 0 | Live agent (one simulator) | 0.058 | 45 | 359 of 2999 | - | none |
| Off Line | 1 | Live agent (one simulator) | 0.088 | 69 | 1054 of 2998 | - | none |
| Off Line | 0 | PoE-World rules | 0.119 | 93 | 1246 of 2999 | 249 / 21 | none |
| Off Line | 1 | PoE-World rules | 0.101 | 79 | 1649 of 2999 | 130 / 22 | none |

- PoE-World rules against the live agent: +0.000 (90% interval -0.081 to +0.097). Against the previous run (run 2): +0.019 (-0.083 to +0.128).

## Off Line, where the planner played

| | Run 2 | Run 3 |
|---|---|---|
| Score, two repeats | 0.058 / 0.072 | 0.119 / 0.101 |
| Moves by the planner, of 2,999 | 214 / 227 | 1,246 / 1,649 |
| First program accepted, seconds into the game | 370 / 360 | 155 / 135 |
| Median points of a run, planner / fallback, repeat 0 | 9 / 14 | 74 / 13 |
| Same, repeat 1 | 13 / 14 | 17 / 13 |

## Why the planner sat out elsewhere

| Game | Reason, two repeats |
|---|---|
| Asteroid Capitalist | Movement error above that of assuming constant speed, in all 5 programs |
| Blarglike | Movement was better than constant speed, but the programs foresaw 0 of 2 ends of a run, or saw all inputs as worth the same |
| Cavebots | "The player was not seen moving"; later programs saw all inputs as worth the same, or foresaw 0 of 9 ends |

## Learning time and naming the player

- The first full round of learning took 208 s on average instead of 246 s (8 games each), and got slower in 2 of 8 (Blarglike 1, Cavebots 1). A first, not yet accepted draft came after 17 to 37 s.
- Qwen-4 answered 1,029 questions about the player and 1,013 answers were used. Whether they were right was not measured.

## Caveats

- This run used the first form of the relaxed safety check, for every game (see player_and_speed.md). No Blarglike program was ever put to use, so that score is unaffected.
  Whether it played a part in Off Line was not recorded. Run 2 accepted programs there with the strict check, but this run's could not be rechecked.
- Detection, speed and the relaxed check were all on, so their effects cannot be told apart.
- In Asteroid Capitalist the score reader timed out at the last moment (600 s); the best score up to then counts.
