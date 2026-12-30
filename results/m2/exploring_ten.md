# Exploring phase on ten games, 5 minutes each: set and rule written before the run

Written on 30 Dec 2026, before any score was seen. The set is `ten` in [game_sets.json](../../experiments/game_sets.json).

- **Games:** the four public ones (Asteroid Capitalist, Off Line, Cavebots, Blarglike) and six of our own (Rain Dodge, Brick Wall, Lane Rush, Gem Thruster, Tile Merge, Coil Snake). All are development games: this shows how wide the effect is, not whether it holds on unseen games. That is [the held-out test](exploring_heldout.md).
- **Plays:** seed 16, once without and once with exploring, 5 minutes a game: 20 games, 10 pairs. Qwen4-35B-A3B, internet off.
- **Counts as a gain:** the average gain is above zero, and exploring is better in at least 7 of the 10 games. A tie counts as not better. By luck alone 7 or more of 10 would come up in 17% of cases.
- **What 5 minutes leave out:** in the 10-minute games of Off Line with exploring the planner first took over after 4.8 and 5.3 minutes. At 5 minutes it will play little or nothing, so this mostly measures what exploring does for the model's own play, less the 8 to 45 seconds it costs.

# Result (30 Dec 2026): not a gain

Better in 6 of 10 games, where the rule asks for 7, and the average fell from 0.254 to 0.174. Both parts of the rule fail. One play each way per game, no warnings.

| Game | Without | With | Difference | Planner's moves, without / with |
|---|---|---|---|---|
| Asteroid Capitalist | 0.139 | 0.151 | +0.012 | 19% / 0% |
| Off Line | 0.035 | 0.049 | +0.014 | 4% / 8% |
| Cavebots | 0.207 | 0.252 | +0.045 | 0 / 0 |
| Blarglike | 0.001 | 0.002 | +0.001 | 0 / 0 |
| Rain Dodge | 1.000 | 0.667 | -0.333 | 60% / 54% |
| Brick Wall | 0.041 | 0.024 | -0.016 | 0 / 0 |
| Lane Rush | 0.090 | 0.094 | +0.004 | 0 / 0 |
| Gem Thruster | 0.003 | 0.007 | +0.003 | 0 / 63% |
| Tile Merge | 1.000 | 0.484 | -0.516 | 0 / 0 |
| Coil Snake | 0.030 | 0.015 | -0.015 | 0 / 0 |
| **Average** | **0.254** | **0.174** | **-0.080** | |

- **Two games make the whole loss.** On the other eight the average rose by 0.006.
- **Tile Merge:** one run of 4,980 points without exploring decided it. The other runs reached 556 without, and 624, 684, 1,176 and 660 with. The first run with exploring spent 28.6 s and 38 presses on trying keys, in a game where every press moves all tiles.
- **Rain Dodge:** the planner played about as much both ways. Its best run was 107 without (two runs) and 40 with (seven runs).
- **One play each cannot tell** whether exploring caused these two losses or chance did.
- All four public games rose, as they did before; the six others did not (2 of 6). The gain found earlier may belong to the public games.
