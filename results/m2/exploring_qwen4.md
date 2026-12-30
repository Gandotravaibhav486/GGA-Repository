# Exploring phase with Qwen-4: small gain in 12 games, not yet proven

One private Kaggle run, Qwen4-35B-A3B, internet off, 10 minutes a game. The same agent played each game and seed without and with the exploring phase (`PARLIAMENT_EXPLORE=1`). 0 is doing nothing, 1 is the human reference score.

| Game | Without (2 games) | With (2 games) | Planner's share of moves, without / with |
|---|---|---|---|
| Asteroid Capitalist | 0.144, 0.148 | 0.172, 0.165 | 5% / 9% |
| Blarglike | 0.001, 0.001 | 0.001, 0.002 | 0% / 0% |
| Off Line | 0.059, 0.055 | 0.078, 0.059 | 4% / 7% |
| **Average** | **0.068** | **0.080** | |

- With exploring the score was higher in 5 of 6 pairs and equal in one. Difference +0.012, 90% interval +0.002 to +0.021. The interval rests on 3 games and 6 pairs, so it is a hint and no proof.
- It said who the player was in all 6 games: after 10 s in Asteroid Capitalist, 18 to 22 s in Off Line, and by the whole 45 s in Blarglike.
- Cavebots was not played.

## Missed turns in Off Line, from the true positions

| | Missed |
|---|---|
| Without | 290 of 586 (49%) |
| With | 285 of 594 (48%) |

About 30% of the model's answers in these games were Space. The pointer was used at most 6 times in about 900 answers. The rate cannot be compared with the 78% in [missed_turns.md](missed_turns.md): that came from a video of another agent, by another way of measuring.
