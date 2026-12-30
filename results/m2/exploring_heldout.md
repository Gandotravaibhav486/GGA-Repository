# Exploring phase on held-out games: rule written before the run

Written on 30 Dec 2026, before any score was seen.

- **Games:** `radius_raid`, `zero_volt_x`, `space_huggers`, `canvas_cruiser`. Of the nine held-out games these are the four whose brief names keys for moving; exploring presses keys, so in the other five it has little or nothing to try. Only the briefs' controls were read for this choice.
- **Plays:** seeds 14 and 15, each without and with exploring, 10 minutes a game: 16 games, 8 pairs. Same agent, Qwen4-35B-A3B, internet off.
- **Pass:** the average gain over the four games is above zero, and exploring is better in at least 6 of the 8 pairs. A tie counts as not better.
- **If it fails:** exploring goes back to off by default.
- **Reported with it:** the planner's share of the moves in every game. A gain where the planner made no moves is not credited to PoE-World.
- **What it can show:** by luck alone, 6 or more of 8 would come up in 14% of cases. It is an early check, not the plan's final held-out test (95% interval above zero).
- Nobody tunes on these games: their videos and logs are not looked at, only scores, warnings and the planner's share.

# Result (31 Dec 2026): failed, exploring is off by default again

Better in 2 of 8 pairs, where the rule asks for 6; one pair equal, five worse. The average fell from 0.134 to 0.103 (difference -0.031, 90% interval -0.119 to +0.040). No crashes, no warnings.

| Game | Seed | Without | With | Difference |
|---|---|---|---|---|
| Radius Raid | 14 | 0.022 | 0.030 | +0.008 |
| Radius Raid | 15 | 0.029 | 0.018 | -0.012 |
| Zero Volt X | 14 | 0.050 | 0.011 | -0.039 |
| Zero Volt X | 15 | 0.005 | 0.003 | -0.003 |
| Space Huggers | 14 | 0.000 | 0.000 | 0 |
| Space Huggers | 15 | 0.006 | 0.002 | -0.004 |
| Canvas Cruiser | 14 | 0.562 | 0.199 | -0.363 |
| Canvas Cruiser | 15 | 0.399 | 0.565 | +0.165 |
| **Average** | | **0.134** | **0.103** | **-0.031** |

- **The planner made next to no moves in any of the 16 games** (11 of about 3,000 in one game without exploring). These scores are the model's own play. The PoE-World rules added nothing on unseen games, with or without exploring.
- **It does not prove that exploring harms:** the interval includes zero, and one Canvas Cruiser pair makes more than the whole loss.
- With [the ten games](exploring_ten.md) this is the second test in a row without a gain. What held on the four public games (0.136 to 0.227, 14 pairs) did not carry over.
