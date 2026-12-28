# Four public GGA games, first run (27 Dec 2026)

**The PoE-World column is not a valid test.** A bug (one leading space) kept Qwen-4 from ever being asked what ends a run and what scores, so the programs could not
pass the safety check and the planner made 0 moves in all 8 games. The baseline and live agent columns are valid.

| Game | Baseline | Live agent (one simulator) | PoE-World rules | Difference, PoE-World rules - baseline |
|---|---|---|---|---|
| Asteroid Capitalist | 0.188 | 0.253 | 0.174 | -0.014 |
| Blarglike | 0.000 | 0.001 | 0.001 | +0.001 |
| Cavebots | 0.352 | 0.485 | 0.278 | -0.073 |
| Off Line | 0.045 | 0.073 | 0.051 | +0.005 |
| **Average** | **0.146** | **0.203** | **0.126** | **-0.020** |

- Live agent (one simulator) against the baseline: +0.057 (90% interval +0.015 to +0.109), 4 games, 8 pairs.
- PoE-World rules against the baseline: -0.020 (90% interval -0.055 to +0.004), 4 games, 8 pairs.

| Game | Repeat | Agent | Score | Raw score | Moves by the planner | Rules proposed / kept | Warnings |
|---|---|---|---|---|---|---|---|
| Asteroid Capitalist | 0 | Baseline | 0.179 | 1030 | 0 of 2999 | - | none |
| Asteroid Capitalist | 1 | Baseline | 0.198 | 1140 | 0 of 2999 | - | none |
| Asteroid Capitalist | 0 | Live agent (one simulator) | 0.278 | 1600 | 0 of 2999 | - | none |
| Asteroid Capitalist | 1 | Live agent (one simulator) | 0.229 | 1320 | 0 of 2999 | - | none |
| Asteroid Capitalist | 0 | PoE-World rules | 0.188 | 1080 | 0 of 2999 | 830 / 19 | none |
| Asteroid Capitalist | 1 | PoE-World rules | 0.161 | 930 | 0 of 2998 | 762 / 18 | none |
| Blarglike | 0 | Baseline | 0.000 | 1 | 0 of 2999 | - | none |
| Blarglike | 1 | Baseline | 0.000 | 1 | 0 of 2999 | - | none |
| Blarglike | 0 | Live agent (one simulator) | 0.001 | 2 | 0 of 2999 | - | none |
| Blarglike | 1 | Live agent (one simulator) | 0.001 | 2 | 0 of 2999 | - | none |
| Blarglike | 0 | PoE-World rules | 0.001 | 2 | 0 of 2999 | 661 / 20 | none |
| Blarglike | 1 | PoE-World rules | 0.001 | 2 | 0 of 2999 | 549 / 19 | none |
| Cavebots | 0 | Baseline | 0.422 | 253 | 0 of 2999 | - | none |
| Cavebots | 1 | Baseline | 0.282 | 169 | 0 of 2999 | - | none |
| Cavebots | 0 | Live agent (one simulator) | 0.632 | 379 | 0 of 2999 | - | none |
| Cavebots | 1 | Live agent (one simulator) | 0.338 | 203 | 0 of 2999 | - | none |
| Cavebots | 0 | PoE-World rules | 0.287 | 172 | 0 of 2999 | 622 / 17 | none |
| Cavebots | 1 | PoE-World rules | 0.270 | 162 | 0 of 2999 | 520 / 9 | none |
| Off Line | 0 | Baseline | 0.032 | 25 | 0 of 2999 | - | none |
| Off Line | 1 | Baseline | 0.059 | 46 | 0 of 2999 | - | none |
| Off Line | 0 | Live agent (one simulator) | 0.058 | 45 | 359 of 2999 | - | none |
| Off Line | 1 | Live agent (one simulator) | 0.088 | 69 | 1054 of 2998 | - | none |
| Off Line | 0 | PoE-World rules | 0.042 | 33 | 0 of 2999 | 754 / 22 | none |
| Off Line | 1 | PoE-World rules | 0.059 | 46 | 0 of 2999 | 732 / 23 | none |
