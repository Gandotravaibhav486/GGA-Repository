# Foreseeing what ends a run (28 Dec 2026)

In run 3 programs were refused in Blarglike and Cavebots because they foresaw none of the ends of runs. Two causes, both outside the learned rules:

1. **Something runs out, and programs could not see it.** A Blarglike run ends when the battery, printed at the top of the screen, reaches 0. Programs only got boxes and positions.
   The briefs of at least 7 of the known games name such a thing (battery, health, lives, fuel, energy).
2. **Ends that never happened.** Ends counted from Qwen-4's readings in run 3, against the real ones:

| Game | Counted, two repeats | Real |
|---|---|---|
| Cavebots | 54 / 48 | 4 / 2 |
| Blarglike | 22 / 21 | 15 / 15 |
| Off Line | 94 / 94 | 90 / 90 |

## The fixes (`gga_agent/ends.py`), each with a switch

- `PARLIAMENT_METER` (on): Qwen-4 is asked once what runs out in the game, then for its value while playing. Programs get the value; its drain per frame and per key press is fitted,
  and a rule ends the run when it is used up. Qwen-4 writes only what else changes it.
- `PARLIAMENT_REAL_ENDS` (on): an end is taken out when play goes on afterwards, the score has not fallen, the meter has not refilled, the picture has hardly changed, and it does not look more
  like the opening of a run than before. If any of this cannot be told, the end stays.

## Tests without Qwen-4

**Meter.** Blarglike, 7 recordings with one end each (two of them are the same play), battery read from the picture by a test script; the rule fitted on one recording and judged on the others:

| | Ends foreseen | False alarms |
|---|---|---|
| Before | 0 of 42 | 0 of 5,178 |
| With the meter | 42 of 42 | 0 of 5,178 |

The same with 5% of the readings wrong. These are only 6 different ends, seen from several fits.

**Ends that never happened.** Two recordings of each of 14 games, with the score hidden, false ends put in at random:

| | True ends wrongly taken out | Invented ends taken out |
|---|---|---|
| Recordings used to set the limits | 0 of 200 | 147 of 208 |
| Other recordings, ends marked a few frames off | 0 of 211 | 132 of 206 (Cavebots 11 of 16) |

A first version that only compared pictures took out most true ends of Coil Snake and Gem Thruster, and was dropped.

**In the running games** with a stand-in for Qwen-4 that reads the real battery and sometimes wrongly says that a run is over: Blarglike's 3 true ends were kept, the false ones in
play taken out, no errors.

## What was not known before run 4 ([what came of it](four_games_run4.md))

- Whether Qwen-4 names and reads such things rightly, and what it writes with them. No model was used here.
- The thresholds of the safety check are unchanged. But the check asks for foresight only when 2 or more ends are known, so with false ends gone a program may pass it in games with few real ends.
- Cavebots may still be refused because no player is seen moving. That check is as strict as before.
- When a run can only end, the planner prefers standing still to using up the battery. Whether that costs score has to be seen in play.
