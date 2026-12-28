# Four public GGA games, run 4: seeing what ends a run (28 Dec 2026)

Kaggle kernel gga-parliament-m2-ends, code 9370b38, Qwen4-35B-A3B, internet off, 10 minutes a game, 2 repeats. Only the PoE-World agent played again; the baseline and
the live agent are the games of run 1. All fixes were on, the relaxed safety check off. 0 is doing nothing, 1 is the human reference score.

**Reading it:** no gain. The planner, the part that uses the learned rules, moved in 1 of 8 games (Off Line, repeat 0). The other seven were played by the fallback player, so their
scores say nothing about the rules. The average fell from 0.203 in run 3 to 0.153, nearly all of it in Cavebots, where the planner did not move in either run.

| Game | Baseline | Live agent (one simulator) | PoE-World rules | Difference, PoE-World rules - baseline |
|---|---|---|---|---|
| Asteroid Capitalist | 0.188 | 0.253 | 0.161 | -0.027 |
| Blarglike | 0.000 | 0.001 | 0.002 | +0.002 |
| Cavebots | 0.352 | 0.485 | 0.351 | -0.001 |
| Off Line | 0.045 | 0.073 | 0.099 | +0.053 |
| **Average** | **0.146** | **0.203** | **0.153** | **+0.007** |

- Live agent (one simulator) against the baseline: +0.057 (90% interval +0.015 to +0.109), 4 games, 8 pairs.
- PoE-World rules against the baseline: +0.007 (90% interval -0.036 to +0.051), 4 games, 8 pairs.

| Game | Repeat | Agent | Score | Raw score | Moves by the planner | Rules proposed / kept | Warnings |
|---|---|---|---|---|---|---|---|
| Asteroid Capitalist | 0 | Baseline | 0.179 | 1030 | 0 of 2999 | - | none |
| Asteroid Capitalist | 1 | Baseline | 0.198 | 1140 | 0 of 2999 | - | none |
| Asteroid Capitalist | 0 | Live agent (one simulator) | 0.278 | 1600 | 0 of 2999 | - | none |
| Asteroid Capitalist | 1 | Live agent (one simulator) | 0.229 | 1320 | 0 of 2999 | - | none |
| Asteroid Capitalist | 0 | PoE-World rules | 0.144 | 830 | 0 of 2999 | 325 / 18 | none |
| Asteroid Capitalist | 1 | PoE-World rules | 0.179 | 1030 | 0 of 2999 | 223 / 19 | none |
| Blarglike | 0 | Baseline | 0.000 | 1 | 0 of 2999 | - | none |
| Blarglike | 1 | Baseline | 0.000 | 1 | 0 of 2999 | - | none |
| Blarglike | 0 | Live agent (one simulator) | 0.001 | 2 | 0 of 2999 | - | none |
| Blarglike | 1 | Live agent (one simulator) | 0.001 | 2 | 0 of 2999 | - | none |
| Blarglike | 0 | PoE-World rules | 0.003 | 4 | 0 of 2999 | 246 / 16 | none |
| Blarglike | 1 | PoE-World rules | 0.001 | 2 | 0 of 2999 | 257 / 19 | none |
| Cavebots | 0 | Baseline | 0.422 | 253 | 0 of 2999 | - | none |
| Cavebots | 1 | Baseline | 0.282 | 169 | 0 of 2999 | - | none |
| Cavebots | 0 | Live agent (one simulator) | 0.632 | 379 | 0 of 2999 | - | none |
| Cavebots | 1 | Live agent (one simulator) | 0.338 | 203 | 0 of 2999 | - | none |
| Cavebots | 0 | PoE-World rules | 0.305 | 183 | 0 of 2999 | 265 / 17 | none |
| Cavebots | 1 | PoE-World rules | 0.397 | 238 | 0 of 2999 | 219 / 17 | none |
| Off Line | 0 | Baseline | 0.032 | 25 | 0 of 2999 | - | none |
| Off Line | 1 | Baseline | 0.059 | 46 | 0 of 2999 | - | none |
| Off Line | 0 | Live agent (one simulator) | 0.058 | 45 | 359 of 2999 | - | none |
| Off Line | 1 | Live agent (one simulator) | 0.088 | 69 | 1054 of 2998 | - | none |
| Off Line | 0 | PoE-World rules | 0.132 | 103 | 1338 of 2999 | 207 / 23 | none |
| Off Line | 1 | PoE-World rules | 0.065 | 51 | 0 of 2999 | 434 / 25 | none |

## Did the two new parts work with Qwen-4?

| Game | What Qwen-4 said runs out, two repeats | Used up at the end of a run? |
|---|---|---|
| Blarglike | battery / battery | yes: 1 per key press, explains every end |
| Asteroid Capitalist | lives / lives | no / yes, no steady drain found |
| Cavebots | core HP / energy | never read well enough to fit / no |
| Off Line | health / nothing | hardly (1 end in 10) / - |

| Game with a known truth | Real ends | Real ends found | False ends left |
|---|---|---|---|
| Blarglike | 14 / 14 | 14 / 14 | 4 / 2 |
| Off Line | 87 / 128 | 87 / 126 | 3 / 0 |

- The false-end filter took nothing out in Blarglike. In Off Line it took out 4 ends, all of them real, though each was also counted at another reading.
- In Cavebots it took out 26 and 25, and 40 and 30 were still counted over the game (54 and 48 in run 3). The real number was not measured in this run.

## Why the planner sat out

| Game | Reason, two repeats |
|---|---|
| Asteroid Capitalist | Movement error too large, in all 4 programs |
| Blarglike | "The player was not seen moving" / all inputs worth the same; the last version failed on the newest film, with an error of 1.005 where it must be below 1 |
| Cavebots | Movement error too large (6.15 and 1.77), though better than constant speed |
| Off Line, repeat 1 | First program accepted by the writer, then wrong on the newest film (error 2.836); the next two had movement errors just above 1 |

Missing ends was no longer the reason given in Blarglike or Cavebots, but only the first failed check is recorded, so it may still be a problem behind the others. Programs were put to use in 1 of 4 games; the aim was 3.

## Off Line, repeat 0

First program put to use after 278 s (155 s in run 3). Median points of a run: 30 where the planner made most moves (27 runs), 11 otherwise (61 runs).

## Learning time

The first full round took 250 s on average, against 208 s in run 3, and was 15 to 126 s slower in 5 of 8 games, about the same in the rest. Whether the new questions to Qwen-4 caused this was not tested.
Four of the eight games finished only one round.

## Caveats

- Two repeats a game: differences of this size can be luck. All fixes were on together, so their effects cannot be told apart.
- In Asteroid Capitalist the score reader timed out at the last moment (600 s); the best score up to then counts.
