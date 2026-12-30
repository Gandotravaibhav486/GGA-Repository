# Ideas A and B on the Mac: both local rules pass (30 Dec 2026)

A tells the model what the exploring found (`PARLIAMENT_LESSON`), B explores again when stuck (`PARLIAMENT_AGAIN`). Both are off by default. The rules are those of [the plan](explore_again_plan.md). The model was a stand-in that answers from the game's true state, so nothing here says that Qwen-4 scores more with them.

| Idea | Rule | Result |
|---|---|---|
| A | at least 90% of 40 labels sit on a real thing | **46 of 46**: 37 in six Blarglike games, 9 in Off Line |
| B | starts in 4 of 4 Blarglike games before minute 4 | **4 of 4**, after 119, 119, 137 and 138 s, by its rule on the Kaggle recordings |
| B | never while the planner plays | **11 starts in four Off Line recordings, no planner move from 5 s before to 20 s after.** In the four Blarglike recordings 10 of 20 starts had one single planner move in that time |

The replay on recordings leaves out one condition of B (something is left to find), so the true agent starts less often.

## What went wrong first

1. **The first six games do not count.** Up to eight games ran at once and the agent missed about half of the pictures; in 5 of 6 it never learned the map. Its labels were right in 11 of 33. Played again two at a time.
2. **A showed a picture with nothing marked** in two of two games: it was taken while one level faded into the next. It now waits until things are seen.
3. **B never started in one game of four:** it waited because a program was allowed to play, but the program made 1.5% of the moves. It now waits when the planner had at least 5% of the moves of the last 90 s. In Off Line with exploring it had 41 and 46% on seeds 12 and 13. This changes how "the planner is not playing" is measured, after these local games and before any Kaggle test.

## What the pictures show

- Moving enemies often get no letter in Blarglike, so A may not warn of them.
- In one Off Line game of two, nothing got a letter: the stand-in had named no thing.
- Best points in 10-minute Blarglike games, two each: neither 3 and 2, B only 2 and 4, both 4 and 3. Too few to say anything.
