# Four public GGA games, rerun after the fix (28 Dec 2026)

Only the PoE-World agent played again; the baseline and live agent scores are those of the first run, from an earlier session.
Qwen-4 now writes what ends a run and what scores, in all 8 games.

**No proven gain.** The average is +0.039 over the baseline, but the 90% interval includes 0, and it is below the live agent (0.185 against 0.203).
The planner made moves only in Off Line (214 and 227 of 2999, about 7%). In the other three games every program was refused and the
baseline policy played, so their differences, including Cavebots' +0.129, do not come from PoE-World's planning.

Why programs were refused: Asteroid Capitalist, movement predicted worse than constant velocity; Blarglike, inputs make no difference in the
program, or the player was not seen moving; Cavebots, the player was not seen moving, or movement errors too large in the final check.

| Game | Baseline | Live agent (one simulator) | PoE-World rules | Difference, PoE-World rules - baseline |
|---|---|---|---|---|
| Asteroid Capitalist | 0.188 | 0.253 | 0.194 | +0.005 |
| Blarglike | 0.000 | 0.001 | 0.001 | +0.001 |
| Cavebots | 0.352 | 0.485 | 0.481 | +0.129 |
| Off Line | 0.045 | 0.073 | 0.065 | +0.019 |
| **Average** | **0.146** | **0.203** | **0.185** | **+0.039** |

- Live agent (one simulator) against the baseline: +0.057 (90% interval +0.015 to +0.109), 4 games, 8 pairs.
- PoE-World rules against the baseline: +0.039 (90% interval -0.007 to +0.114), 4 games, 8 pairs.

| Game | Repeat | Agent | Score | Raw score | Moves by the planner | Rules proposed / kept | Warnings |
|---|---|---|---|---|---|---|---|
| Asteroid Capitalist | 0 | Baseline | 0.179 | 1030 | 0 of 2999 | - | none |
| Asteroid Capitalist | 1 | Baseline | 0.198 | 1140 | 0 of 2999 | - | none |
| Asteroid Capitalist | 0 | Live agent (one simulator) | 0.278 | 1600 | 0 of 2999 | - | none |
| Asteroid Capitalist | 1 | Live agent (one simulator) | 0.229 | 1320 | 0 of 2999 | - | none |
| Asteroid Capitalist | 0 | PoE-World rules | 0.168 | 970 | 0 of 2999 | 307 / 18 | none |
| Asteroid Capitalist | 1 | PoE-World rules | 0.219 | 1260 | 0 of 2999 | 296 / 19 | none |
| Blarglike | 0 | Baseline | 0.000 | 1 | 0 of 2999 | - | none |
| Blarglike | 1 | Baseline | 0.000 | 1 | 0 of 2999 | - | none |
| Blarglike | 0 | Live agent (one simulator) | 0.001 | 2 | 0 of 2999 | - | none |
| Blarglike | 1 | Live agent (one simulator) | 0.001 | 2 | 0 of 2999 | - | none |
| Blarglike | 0 | PoE-World rules | 0.001 | 2 | 0 of 2999 | 329 / 20 | none |
| Blarglike | 1 | PoE-World rules | 0.000 | 1 | 0 of 2999 | 334 / 16 | none |
| Cavebots | 0 | Baseline | 0.422 | 253 | 0 of 2999 | - | none |
| Cavebots | 1 | Baseline | 0.282 | 169 | 0 of 2999 | - | none |
| Cavebots | 0 | Live agent (one simulator) | 0.632 | 379 | 0 of 2999 | - | none |
| Cavebots | 1 | Live agent (one simulator) | 0.338 | 203 | 0 of 2999 | - | none |
| Cavebots | 0 | PoE-World rules | 0.728 | 437 | 0 of 2999 | 321 / 19 | none |
| Cavebots | 1 | PoE-World rules | 0.233 | 140 | 0 of 2999 | 312 / 18 | none |
| Off Line | 0 | Baseline | 0.032 | 25 | 0 of 2999 | - | none |
| Off Line | 1 | Baseline | 0.059 | 46 | 0 of 2999 | - | none |
| Off Line | 0 | Live agent (one simulator) | 0.058 | 45 | 359 of 2999 | - | none |
| Off Line | 1 | Live agent (one simulator) | 0.088 | 69 | 1054 of 2998 | - | none |
| Off Line | 0 | PoE-World rules | 0.058 | 45 | 214 of 2999 | 289 / 19 | none |
| Off Line | 1 | PoE-World rules | 0.072 | 56 | 227 of 2999 | 331 / 22 | none |
