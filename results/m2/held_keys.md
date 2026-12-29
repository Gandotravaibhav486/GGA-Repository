# Finding the player when keys are held, and two fixes to the exploring phase

Local games only, with a stand-in for Qwen-4: no Kaggle run. All of it is part of the exploring phase, which stays **off by default** (`PARLIAMENT_EXPLORE=1`). Nothing here shows a higher score yet.

## Held keys (`gga_agent/held.py`)

A look (kind of object) is the player if its speed changes the way a key points when that key goes down, far more often than when none does. Keys are held for mixed lengths in mixed order, 16 s at most and only
until the player is known. If it is still not known, every later press of normal play is counted too, which costs no play.

**Built on** Off Line, Asteroid Capitalist and Rain Dodge. **Sealed until the finder was frozen:** Gem Thruster, Gap Runner, Brick Wall, Coil Snake, 2 games of 1.5 minutes each.

| Unseen game | Player found | How |
|---|---|---|
| Brick Wall | 2 of 2 | taps once, held keys once |
| Gap Runner | 2 of 2 | taps |
| Coil Snake | 2 of 2 (both games went the same way, so it is one result) | held keys |
| Gem Thruster | **0 of 2**, nor in a longer game | runs end within seconds |

So 3 of 4 unseen games; the exploring phase before this found it in none of them, on other seeds. How right the taps were was checked on a later game each of Gap Runner and Brick Wall: right.

**A bug found after that test.** In one Off Line game the pictures given to the tracker as proof were all wrong: the tracker's number for the player had jumped to things of other sizes, and the jumps passed for movement. Now a
thing must keep its size. The games above were played before this change. After it, 8 games of Off Line, Asteroid Capitalist, Brick Wall and Coil Snake: found in 5, **every proof on the true player**, undecided in 3 (Off Line 2 of 3,
Coil Snake 1 of 1). With the keys shifted in time, so that nothing can answer them, it named nobody in 336 tries on 28 films.

## Step size (`gga_agent/spot.py`)

The step is measured in a smaller picture and can be 3 of its pixels off, but only sizes within 6% were tried. Now the range follows from that, the start of the grid is fitted too, and looks are counted per square.

| Blarglike, true step 45.45 px, first guesses of 40 to 50 px | Before | After |
|---|---|---|
| Fits that were right | 6 of 18 | **18 of 18** |
| Different looks in a live game (about 16 is right) | 180 to 292 | 25 and 163 (a longer game) |

## Rewards that come later (`gga_agent/explore.py`, `gga_agent/aims.py`)

If points come later in the same run, what was touched before is noted as "later" instead of "nothing", and is gone to before what is known to score. It is no proof of a goal, only no longer evidence against one. **Shown in tests
with made-up games only:** in the two live games of Blarglike since then, no such case came up.

## Not solved

- Games whose runs end within seconds (Gem Thruster), and often Off Line.
- With held keys the player is found, but the agent does not yet go and touch things there.
