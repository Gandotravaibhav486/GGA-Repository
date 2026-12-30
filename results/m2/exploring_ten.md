# Exploring phase on ten games, 5 minutes each: set and rule written before the run

Written on 30 Dec 2026, before any score was seen. The set is `ten` in [game_sets.json](../../experiments/game_sets.json).

- **Games:** the four public ones (Asteroid Capitalist, Off Line, Cavebots, Blarglike) and six of our own (Rain Dodge, Brick Wall, Lane Rush, Gem Thruster, Tile Merge, Coil Snake). All are development games: this shows how wide the effect is, not whether it holds on unseen games. That is [the held-out test](exploring_heldout.md).
- **Plays:** seed 16, once without and once with exploring, 5 minutes a game: 20 games, 10 pairs. Qwen4-35B-A3B, internet off.
- **Counts as a gain:** the average gain is above zero, and exploring is better in at least 7 of the 10 games. A tie counts as not better. By luck alone 7 or more of 10 would come up in 17% of cases.
- **What 5 minutes leave out:** in the 10-minute games of Off Line with exploring the planner first took over after 4.8 and 5.3 minutes. At 5 minutes it will play little or nothing, so this mostly measures what exploring does for the model's own play, less the 8 to 45 seconds it costs.
