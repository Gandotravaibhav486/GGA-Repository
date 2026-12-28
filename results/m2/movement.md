# Foreseeing how things move (28 Dec 2026)

In run 4 the planner moved in 1 of 8 games, mostly because programs were wrong about where things are a second later. Replaying the learner on recordings, with rules Qwen-4 wrote in
runs 2 to 4, showed that much of this was not Qwen-4's doing:

1. **Only the 6 busiest kinds of things got rules; all others were foreseen standing still.** In one Asteroid Capitalist recording that alone raised the error of the other things from 0.27 to 0.97 widths.
2. **More rules could make a program worse.** Rules were picked by the next frame alone, five a kind. In Off Line three copies of "left moves left" pushed out "right moves right": error 0.08 after round
   one, 2.04 after round two.
3. **Numbers were guessed.** Qwen-4 wrote the player's speeds from a few lines of text, and most players also have friction, gravity or walls.

## The fixes (`gga_agent/parliament.py`), each with a switch, all on

- `PARLIAMENT_REST`: kinds without rules keep their speed or stand still, whichever was nearer the truth on the film.
- `PARLIAMENT_AHEAD`: rules that always say the same count once; then rules are added and taken out one at a time while that brings things nearer to where they really are a second later. Weights still come from
  the paper's likelihood. **This departs from the paper**, which picks rules by the next frame alone.
- `PARLIAMENT_MEASURE`: one more rule per kind and direction, with friction, drift, the effect of each held key and walls fitted to the film. Numbers are chosen by how well those of one half of the film do on
  the other, and speeds are kept within those seen. **Also not in the paper**, where the model writes every rule. Example, Gem Thruster: gravity 0.69 and thrust -1.30 in one recording, 0.69 and -1.29 in the other.

With these three and the earlier switches off, rules, programs and verdicts are those of the code before 28 December (checked on Off Line).

## Tests on recordings, no new model calls

90 seconds a recording: learned on 40 s, judged on the next 20 s by the unchanged movement check. Rules for the four public games are those Qwen-4 wrote in earlier runs; for the other games key rules
made by hand and Qwen-4's rules for other games stand in.

| Movement check passed | Before | Now |
|---|---|---|
| 60 recordings looked at while building | 9 | 27 |
| **22 recordings never used, code frozen before** | **1** | **10** |

What each part does, on the first 24 recordings with the first version of the code: 2 passed before, 2 with `REST`, 4 with `REST` and `AHEAD`, 6 with `REST` and `MEASURE`, 9 with all three.

By game, now (before), looked-at and unused recordings together:

| Game | Passed | | Game | Passed |
|---|---|---|---|---|
| Off Line | 7 of 7 (2) | | Drone Turret | 6 of 7 (6) |
| Cavebots | 2 of 5 (2) | | Brick Wall | 4 of 7 (0) |
| Asteroid Capitalist | 1 of 7 (0) | | Lane Rush | 3 of 7 (0) |
| Blarglike | 0 of 7 (0) | | Coil Snake | 0 of 7 (0) |
| Gem Thruster | 7 of 7 (0) | | Gap Runner | 0 of 7 (0) |
| Rain Dodge | 7 of 7 (0) | | Tile Merge | 0 of 7 (0) |

## What is still wrong

- **The aim, programs passing in at least 3 of the 4 public games, is not met.** Only Off Line passes reliably.
- Blarglike: the player is never seen moving in these recordings, so the check refuses every program, as it should.
- Asteroid Capitalist: in the recordings looked at closely the tracker often follows a drifting rock and takes it for the ship. Rules for movement cannot repair that.
- Cavebots: no player is seen moving in most recordings, and on the 17 s of film after the test the program did worse than constant speed in 3 of 5, in 2 of them because of the new choice of rules.
- Gap Runner: jumping only from the ground is not something the measured rule can say. Coil Snake and Tile Merge move in steps on a grid, which nothing here captures.
- This is the movement check only. A program must also foresee the ends of runs and show that inputs matter.

## Other caveats

- The first held-back recordings (24, then 12) showed two faults of the new code (walls that pushed, speeds without limit). They were repaired, so those recordings count as looked at above.
- For most of these recordings the player was pointed out from the recorded truth now and then, as right answers of Qwen-4 would. In play it can answer wrongly.
- The choice of rules takes time: two rounds without the model took 11 s on average on this computer instead of 3 s.
- Off Line and Asteroid Capitalist also ran live for 3 minutes each with a stand-in for Qwen-4: no errors, no late moves. No program was accepted there; the stand-in's answers are not meant to be good.
