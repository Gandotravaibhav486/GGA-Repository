# An exploring phase at the start of each game

**Correction, 30 Dec 2026:** the stand-in for Qwen-4 in the local games below had a bug: none of its moves were usable, so the agent's random fallback moves played in both arms. The comparison is therefore exploring against random moves, not against a model's moves. Kaggle runs are not affected.

Local games only: no Kaggle run and no answers from Qwen-4. **Result: built and tested, no gain shown, so it was off by default at the time**. Two later runs with Qwen-4 did show a gain, and it was on for a day ([exploring_qwen4.md](exploring_qwen4.md)); then it [failed on held-out games](exploring_heldout.md) and is off again. `PARLIAMENT_EXPLORE=1` turns it on.

## What was built (`gga_agent/explore.py`, `gga_agent/spot.py`)

1. **Try the keys.** Opposite keys are tapped in turn. What moves back and forth in time with them, in the pictures alone, is the player. Two separate finds must agree.
2. **See the squares.** If a press is a fixed step, the picture is cut into squares of that size, and squares that look unlike the rest are taken for things.
3. **Touch them.** The player walks to one thing of each kind, round walls, and it is noted whether points or the end of the run followed. At most 45 s.

If the player is not proven by the keys, exploring ends after step 1. There are no rules for single games.

## Comparison: 11 pairs of games of 3.2 minutes, one with it and one without

A small program stood in for Qwen-4: it reads the true score, names the player rightly 3 times in 4, presses random keys, and **always writes the same few programs**. So these games can show whether the
player is found and what exploring costs. They cannot show whether Qwen-4 would write better programs from the richer film, and the scores are those of random play.

| Game | Exploring took | Player proven by the keys | Right player followed, without | with | Score without | with |
|---|---|---|---|---|---|---|
| Blarglike, r4 | 42 s | yes | 55% | 57% | 0.002 | 0.002 |
| Blarglike, r5 | 42 s | yes | 84% | 97% | 0.002 | 0.002 |
| Lane Rush | 8 s | yes | 87% | 84% | 0.068 | 0.060 |
| Off Line | 18 s | no | 66% | 64% | 0.041 | 0.072 |
| Asteroid Capitalist | 14 s | no | 78% | 68% | 0.085 | 0.043 |
| Cavebots | never began | no | no player | no player | 0.000 | 0.000 |
| Gem Thruster * | 21 s | no | 98% | 93% | 0.003 | 0.003 |
| Gap Runner * | 18 s | no | 95% | 94% | 0.047 | 0.075 |
| Brick Wall * | 18 s | no | 96% | 96% | 0.041 | 0.024 |
| Tile Merge * | 16 s | no | no player | no player | 0.222 | 0.030 |
| 2048 * | 14 s | no | no player | no player | 0.000 | 0.009 |

\* Never used while building it. One pair per row, so single differences are mostly chance.

- **The player was proven in 2 of 10 games, both of them games it was built on, and in none of the five new ones.** It works where one press is one step. It does not where keys are held (Off Line, Gem Thruster) or
  where no single thing is the player (Tile Merge, 2048).
- **No more programs pass the checks.** One did without exploring (Gem Thruster, where the planner then made 350 of 959 decisions) and none with it.
- **In Blarglike it does what it was meant to:** it walked to a food and to the exit in both games, and the first run got to a score of 2 instead of 1. It recorded that the exit brought points and the food did not
  at once. The best score of the game was 3 either way.

## Known faults

- In Blarglike 266 to 292 different "looks" of squares were counted where there are about 16. Changing screens add most of them.
- A reward that comes later is not credited to what earned it, such as the food in Blarglike.
- In Cavebots the phase never began.

## Tests

`gga_agent/tests/explore.py` plays a made-up game seen only as pictures: the player and step are found, both coins and the harmless thing are touched, only coins count as goals, it stops when nothing answers the keys, and
an error ends only the exploring. `gga_agent/tests/switches.py` covers the switch. The other tests and the recorded footage of the four public games pass on the final code.
