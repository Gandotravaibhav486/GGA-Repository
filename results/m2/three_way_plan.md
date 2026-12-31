# H08, H02 without exploring, H02 with exploring, H02 with the coach: rule written before the run

Written on 31 Dec 2026, before the run and before any of its scores. The coach was added the same day, also before the run. Not started; it waits for the user's go-ahead.

**Why:** H02 with exploring scored 0.089 on the public leaderboard, our H08 entry 0.180. H02 without exploring has never been submitted, so the leaderboard does not say which part loses the points.

| Name | Code |
|---|---|
| `h08` | The agent of `gga-sub-qwen4-reflex-h08`, as submitted on 30 Dec |
| `h02_off` | `gga_agent/` at `8d973b7`, exploring off |
| `h02_on` | The same with exploring on, as submitted on 31 Dec |
| `h02_coach` | `gga_agent/` at `a8c6349`, exploring off, coach on: a strategy for the backup player about every 20 s (`gga_agent/coach.py`). All else that is new in it since `8d973b7` is switched off or only a record |

- **Games (8):** `radius_raid`, `zero_volt_x`, `space_huggers`, `canvas_cruiser`, `gap_runner`, `drone_turret`, `canvas_td`, `g2048`. The first four are held out and were already used once for H02's exploring test; only their scores, warnings and counts are read, and they get no video. The last four are development games on which H02 was never tuned or tested. H08 was tested (not tuned) on `drone_turret` and `canvas_td`. The other five held-out games stay unused.
- **Plays:** seeds 17 and 18, never used before, 9 minutes a game: 64 games, 16 per agent, about 11 hours. 9 minutes and not the competition's 10, because Kaggle ends a session after 12 hours. One game at a time. The four agents play the same game and seed right after each other, and who goes first changes each time.
- **Record of rules (added 31 Dec, before the run):** all H02 versions write down every rule Qwen-4 wrote, whether it is in use and why not (`gga_agent/rulelog.py`, table by `experiments/rules.py`). For held-out games only counts and reasons, no names and no code. It changes nothing in what is kept: on two made-up films the program is the same letter by letter as without it.
- **Record of strategies:** each with the score before and after it (`experiments/strategies.py`); for held-out games without the text.
- **Videos:** of the development games with seed 17 only.
- **If the coach does not work** in its short game at the start, it is left out and the other three play on.
- **Stopping:** by the clock only (680 minutes). Only games that all agents finished count, so a run that is cut short can still be read.

## What the scores decide

"Clearly better" means: better in at least 12 of the 16 pairs (an equal score counts for neither), and a higher average. By luck alone that comes up in under 4% of cases, for one comparison in one direction; with several comparisons the chance that one of them is luck is higher, so a win is tested again before it is believed.

| Comparison | If clear | If not clear |
|---|---|---|
| `h02_off` against `h08` | The better one is the base for further work | No winner; H08 stays the base because of its leaderboard score |
| `h02_on` against `h02_off` | Worse: exploring is dropped. Better: it is tested again on more games | Exploring stays off |
| `h02_coach` against `h02_off` | Worse: the coach is dropped. Better: it is tested again on more games | The coach stays off |

**H02 may be submitted again only if** one of its three versions has at least H08's average, and H08 is better in no more than 8 of the 16 pairs.

With fewer than 16 finished pairs, "clearly" asks for at least three quarters of them, and nothing is decided below 12.

## Limits

- All four share one model server. It has H08's change that lets requests with pictures reuse the text they have in common, and H02's room for 12 requests at once. H02's submission did not have the first, H08's had room for 4. So a loss caused by H02's own server settings would not show here.
- Two seeds a game find big differences only. The averages are mostly made by `canvas_cruiser`, `canvas_td` and `g2048`, where scores are high; the count of pairs weighs all games alike.
- Reported with every score: the planner's share of moves, the number of model replies and the typical reply time. In 5-minute games of Off Line H08 had 954 replies at 0.20 s and H02 404 at 0.28 s, on different seeds and servers: a possible cause, not yet a finding.
- The score readers are the host project's and the practice pack's, not the organisers'.

## Second run, at the same time

Written on 31 Dec 2026 before any score of either run. The first run has the coach only without exploring; this one asks whether the coach helps **with** exploring.

- **Agents:** `h02_on` and `h02_both`, both `gga_agent/` at `a8c6349` with exploring on; only the coach differs. Not the same code as `h02_on` of the first run, and another server: scores are compared inside a run only.
- **Plays:** the same 8 games, seeds 17, 18 and 19, 10 minutes: 48 games, 24 pairs, about 8.5 hours. No videos.
- **Clear:** better in at least 18 of 24 pairs (by luck about 1%) and a higher average; with fewer pairs three quarters of them, nothing below 12. Better: the coach is tested on more games. Worse: it is not used with exploring. It decides nothing about a submission, H08 does not play here.
