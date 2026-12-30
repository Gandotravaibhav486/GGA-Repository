# Mixing exploring with playing: plan and pass rules, before anything is built

Written on 30 Dec 2026. Nothing here is built or tested yet.

## What the recordings say

- **Blarglike:** in all four games with exploring, the best score of the game (2, 3, 2, 3) was reached in the first minute, and nine more minutes never beat it. Exploring found that the stairs bring points. The model is not told, and the switch that would let plans use it (`PARLIAMENT_GOALS`) is off. The planner made no move, as its rules did not pass the check in time.
- **"The score is flat" is not enough as a signal.** In Off Line with exploring, the best score stood still in 26 of 36 minutes, and in 11 of those 26 the planner was playing. Exploring again whenever the score is flat would interrupt it.
- **"The rules predict badly" cannot tell when to explore in Blarglike yet:** there the rules are about as bad as a simple guess all the time.
- **Noise:** without exploring, plays of one game differ by about 20% (standard deviation / average). Off Line with exploring gave 0.06, 0.08, 0.30 and 0.31.

## The ideas, each behind its own switch, off by default

| | Idea | Must pass on this Mac first | Must pass on Kaggle, 4 seeds |
|---|---|---|---|
| A | **Use what was found.** The model gets a picture with the player and each kind of thing marked, what each key does and what each touch brought, and is asked once for a strategy | At least 90% of 40 labels right, checked by hand in Blarglike, Off Line and Cavebots | Blarglike: better in 4 of 4, and a typical (median) score of 6 or more, twice the best so far |
| B | **Explore again when stuck.** 20 s more when the best score has been flat for 90 s, the planner is not playing, and something is still untried. At most a quarter of the game | On recordings: starts in 4 of 4 Blarglike games before minute 4, never while the planner plays | The same |
| C | **Longer first phase:** 90 s instead of 45 | Touches at least 2 more kinds of things in Blarglike | The same |
| D | **Explore when the rules are surprised** | On recordings: at least 3 times as many surprises at first meetings with a kind of thing as at later ones | Only planned if this passes |

A and B are built first. C changes little: only Blarglike uses the whole 45 s, Off Line was done after 26 to 32 s. D waits for better rules.

**No harm, for every idea:** in Off Line it is as good or better in at least 2 of 4 seeds, and it never interrupts the planner.

## How many plays, on which games

1. **Blarglike and Off Line, 4 seeds:** without, A, B. 24 games. By luck alone, 4 of 4 comes up in 6% of cases.
2. **What passed, on eight games, 2 seeds:** the four public ones and Rain Dodge, Brick Wall, Lane Rush and Tile Merge, whose levels change most with the seed. 32 games, 16 pairs. Pass: better in at least 12 of 16, and the 90% interval of the average gain is above zero. By luck alone, 12 or more of 16 comes up in 4% of cases. (Changed on 30 Dec 2026, before any test, from the four public games on 4 seeds: see below.)
3. **Held-out games once, at the very end:** the four with movement keys, 4 seeds, same rule as step 2. Nothing is changed after it. Each further use makes them less of a test.

A failed idea is switched off and reported. A changed idea starts again at step 1, on new seeds.

## What the seed changes

Every pair already plays with the same seed (made from a salt, the game and the repeat, much as the kit's `--salt` does it), and every repeat with another. Played by a fixed bot for 15 s, 30 Dec 2026:

| Same seed twice | Another seed changes the picture | Another seed changes little or nothing |
|---|---|---|
| identical in all 10 games | Asteroid Capitalist, Rain Dodge, Brick Wall, Lane Rush, Gem Thruster, Tile Merge, Coil Snake | Blarglike and Cavebots (nothing), Off Line (0.2% of the picture; the squares come in the same places) |

The kit starts every game's clock at 1 January 2026, so Blarglike's "daily" dungeon is always the same. In three of the four public games more seeds therefore measure how much the model's play varies, not other levels. That is why step 2 now takes eight games instead of more seeds.

**30 Dec 2026:** A and B passed their local rules, see [the results](explore_again_local.md). B counts the planner as playing when it had at least 5% of the moves of the last 90 s.

**31 Dec 2026:** exploring, which A and B build on, [failed on held-out games](exploring_heldout.md) and is off by default. Both switches need `PARLIAMENT_EXPLORE=1` to do anything.
