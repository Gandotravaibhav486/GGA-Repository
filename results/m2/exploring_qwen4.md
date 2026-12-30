# Exploring phase with Qwen-4: better in 11 of 14 pairs on the four public games

**31 Dec 2026: this did not carry over.** No gain on [ten games](exploring_ten.md) or on [held-out games](exploring_heldout.md), so exploring is off by default again.

The four public games in two private Kaggle runs (28 games of 10 minutes, Qwen4-35B-A3B, internet off). Each pair is the same agent on the same game and seed, without and with the exploring phase.

| Game | Without | With | Planner's share of moves, without / with |
|---|---|---|---|
| Asteroid Capitalist (4 pairs) | 0.156 | 0.163 | 15% / 6% |
| Blarglike (4 pairs) | 0.001 | 0.002 | 1% / 0% |
| Cavebots (2 pairs) | 0.325 | 0.556 | 0% / 0% |
| Off Line (4 pairs) | 0.063 | 0.187 | 16% / 25% |
| **Average** | **0.136** | **0.227** | |

Difference +0.091, 90% interval +0.008 to +0.175 (games drawn first, then pairs). Higher in 11 pairs, lower in 1 (Asteroid Capitalist, seed 13), equal in 2. These are the games the agent was built on; no held-out game has been played with it.

# Second run, 30 Dec 2026: 16 games, seeds 12 and 13

| Game | Without | With | Planner's share, without / with |
|---|---|---|---|
| Asteroid Capitalist | 0.127, 0.205 | 0.181, 0.134 | 25% / 4% |
| Blarglike | 0.001, 0.001 | 0.001, 0.002 | 1% / 0% |
| Cavebots | 0.367, 0.283 | 0.592, 0.520 | 0% / 0% |
| Off Line | 0.061, 0.078 | 0.302, 0.309 | 27% / 44% |
| **Average** | **0.140** | **0.255** | |

- **Off Line: the planner earned it.** Both best runs with exploring (236 and 241 points) were played by the planner; the model's own best were 35 and 39. The first run did not show this (0.078 and 0.059, planner 5 to 8%): there the learned rules played only 3 and 5 runs, all short. So whether the rules come out good still varies from game to game.
- **Cavebots: the planner made no move.** The score is time survived. Exploring pressed Q, E and R in the first 30 s, the keys that build bots; without exploring the model first pressed Q after 50 s in one game and 4 minutes in the other. That fits the gain but was not tested on its own.
- Missed turns in Off Line: 296 of 655 without (45%), 208 of 629 with (33%).
- A first attempt at this run ended before any game: the disk read the model at 21 MB/s and the notebook stopped waiting after 45 minutes. It now waits 75.

# First run, 29 Dec 2026: 12 games, seeds 8 and 9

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
