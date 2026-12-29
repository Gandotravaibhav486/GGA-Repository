# Missed turns in Off Line

How often an agent fails to turn left or right when it has to, and why. Measured from the recording and the notebook's log by `experiments/missed_turns.py`:

    python experiments/missed_turns.py VIDEO --log KAGGLE_LOG

- **Back cue:** the player is off the line. It must be moving back within 0.6 s.
- **Dodge cue:** an orange square falls straight at the player and is 0.5 to 1 s away. The player must be out of its path when it arrives.
- **Missed-turn rate:** missed cues / all cues. Lower is better.

## First use: one recording of the `gga-sub-qwen4-reflex-h08` notebook

This is a different agent from `gga_agent/`. The PoE-World agent has not been measured yet.

| Time allowed to turn back | Missed | Back to the line | Dodge | Attempts that start off the line | Too slow |
|---|---|---|---|---|---|
| 0.4 s | 39 of 50 | 32 of 35 | 7 of 15 | 17 of 17 | 10 |
| **0.6 s** | **39 of 50** | 32 of 35 | 7 of 15 | 17 of 17 | 8 |
| 1.0 s | 32 of 48 | 25 of 33 | 7 of 15 | 13 of 17 | 9 |

| Why, at 0.6 s | Misses |
|---|---|
| Pressed Space instead of steering | 12 |
| Too slow: right key too late (6), no answer in time (2) | 8 |
| Wrong direction | 7 |
| Used the mouse, which this game ignores | 6 |
| Waited (4) or pressed another key (2) | 6 |

- **Slow answers explain about 1 miss in 4.** The typical answer takes 0.2 s, in which the player slides 48 pixels, more than its own width of 32.
- **17 of 31 attempts start with the player sliding off the line,** 15 of them the way the agent last steered before. The game's restart does not reset the player's movement. How the movement is left over was not checked.

## Limits

- One recording. The windows were chosen by hand, so three are shown.
- The log holds the model's answers only. Keys pressed by that agent's automatic dodging are not in it, so a cause can be wrong where that part acted.
- The clocks of log and video are matched by a single shift: 30 of 31 attempts then start just after a Space.
- Six cues were checked by eye against the pictures and agreed.
- The script knows Off Line's colours and speeds. It is for measuring only: no agent uses it, and it does not work on other games.
