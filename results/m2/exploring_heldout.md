# Exploring phase on held-out games: rule written before the run

Written on 30 Dec 2026, before any score was seen.

- **Games:** `radius_raid`, `zero_volt_x`, `space_huggers`, `canvas_cruiser`. Of the nine held-out games these are the four whose brief names keys for moving; exploring presses keys, so in the other five it has little or nothing to try. Only the briefs' controls were read for this choice.
- **Plays:** seeds 14 and 15, each without and with exploring, 10 minutes a game: 16 games, 8 pairs. Same agent, Qwen4-35B-A3B, internet off.
- **Pass:** the average gain over the four games is above zero, and exploring is better in at least 6 of the 8 pairs. A tie counts as not better.
- **If it fails:** exploring goes back to off by default.
- **Reported with it:** the planner's share of the moves in every game. A gain where the planner made no moves is not credited to PoE-World.
- **What it can show:** by luck alone, 6 or more of 8 would come up in 14% of cases. It is an early check, not the plan's final held-out test (95% interval above zero).
- Nobody tunes on these games: their videos and logs are not looked at, only scores, warnings and the planner's share.
