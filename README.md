# GGA: Parliament of physics

Tests whether [PoE-World](https://arxiv.org/abs/2505.10819) (many small, weighted rule programs written by an
LLM) can learn game rules with an **open model and no internet**, and whether small additions help it recover
when the rules change. The target is the Kaggle
[Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent) competition.

## Status

| Step | Result |
|---|---|
| A0: the authors' published models give the paper's accuracy here | **Passed**, 24 of 24 cells within 0.05 ([table](results/A0.md)) |
| Runs offline, local model only | **Passed** in tests |
| Qwen4-35B-A3B on Kaggle, internet off | **Works:** loads in 253 s, learned from 60 Pong frames in 395 s |
| Learning whole demonstrations with Qwen-4 (A1-A3) | In progress |
| Four public GGA games: baseline, live agent, PoE-World rules (`gga_agent/`) | Baseline 0.146, live agent 0.203, PoE-World 0.153 in the newest run (0.203 the run before): no proven gain. The planner played only in Off Line, in 1 of 8 games ([details](results/m2/four_games_run4.md); [run 3](results/m2/four_games_run3.md); [run 2](results/m2/four_games_run2.md); [run 1, not valid](results/m2/four_games_run1.md); [the fixes](results/m2/player_and_speed.md), [ends of runs](results/m2/ends_of_runs.md), [movement](results/m2/movement.md), [finding the player](results/m2/finding_the_player.md), [key presses](results/m2/key_presses.md), [exploring phase](results/m2/exploring.md), [the same with Qwen-4 in Blarglike](results/m2/exploring_blarglike.md), [held keys](results/m2/held_keys.md)) |
| Missed-turn rate in Off Line (`experiments/missed_turns.py`) | Metric ready. Another agent, one recording: 39 of 50 turns missed, about 1 in 4 of them because answers were slow. The PoE-World agent is not measured yet ([details](results/m2/missed_turns.md)) |
| Exploring phase with Qwen-4 (`PARLIAMENT_EXPLORE`, off by default) | Four public games, 14 pairs: 0.136 without, 0.227 with; better in 11, worse in 1. Off Line's gain came from the planner, Cavebots' did not. **No gain on ten games of 5 minutes:** 0.254 without, 0.174 with, better in 6 of 10 ([details](results/m2/exploring_ten.md)). **Held-out games: failed,** 0.134 without, 0.103 with, better in 2 of 8 ([details](results/m2/exploring_heldout.md)). ([four games](results/m2/exploring_qwen4.md)) |
| Leaderboard, 31 Dec 2026 (exploring on) | **0.089** public score; our H08 entry of 30 Dec has 0.180. Which part loses the points is not known |
| H08 and three versions of H02, 8 games, 64 plays | [No clear winner](results/m2/three_way.md): H08 0.171, H02 0.181, with exploring 0.187, with the coach 0.178 |
| The coach with exploring on, 8 games, 48 plays | [No clear winner](results/m2/coach_with_exploring.md): 0.177 without, 0.163 with it |
| Names on the player's picture (`PARLIAMENT_LABELS`, off by default) | Names right in 96 to 99% of cases on recordings; [24 pairs](results/m2/labelled_picture.md): **no clear winner** (0.161 with names, 0.172 without; better in 11, worse in 12); only 30% of pictures had names. Late boxes are now moved on; [a second test](results/m2/labels_salted_plan.md) of 56 pairs on a new salt is prepared, not started |
| Telling the model what was found, exploring again when stuck (`PARLIAMENT_LESSON`, `PARLIAMENT_AGAIN`, both off by default) | Both passed their local rules; **no score with Qwen-4 yet** ([results](results/m2/explore_again_local.md), [plan](results/m2/explore_again_plan.md)) |
| Memory of bad moves (`PARLIAMENT_BADMOVES`, off by default) | Finds useless controls, but **no gain** in 7 local games: 0.077 without, 0.076 with. With Qwen-4 on Off Line, 2 plays each way: 0.074 without, 0.086 with, one better and one worse: undecided ([details](results/m2/bad_moves.md)) |
| Rule-change additions, GGA games | Not started |

A0 uses models that GPT-4o wrote for the authors. It shows that the game setup and the scoring are right. It does
not show that Qwen-4 learns equally good rules.

## Layout

| Folder | Contents |
|---|---|
| `upstream/` | The authors' code. The first commit is unmodified; `git diff` against it shows every change |
| `offline/` | Network guard, Qwen-4 server, bundle builder |
| `experiments/` | Checks and comparisons |
| `notebooks/` | Kaggle runs |
| `results/` | Tables and raw scores |
| `tests/` | `python -m pytest tests` |

## Changes to the authors' code

| Change | Why |
|---|---|
| Every LLM call goes to a model server on this machine | No internet, open models only |
| Tokens are counted with Qwen-4's own local file | The old tokenizer was downloaded on first use |
| WorldCoder's built-in GPT-4o programs load only with `worldcoder.use_shipped_code=True` | Otherwise seeds 0-2 of the baseline would silently use GPT-4o |
| Pruning accepts an empty rule list | It crashed when the LLM wrote no object-creation rule |
| Several functions in one LLM code block are split, and comments above them dropped | Qwen-4 writes some replies this way; 72 of 865 rules (8%) were being corrupted |
| Rules are added in transition order, not in the order replies arrive | Otherwise no two runs are alike, even from saved replies |

The learning method itself is unchanged.

## Repeat check A0

    pip install gymnasium==1.0.0 ale-py==0.10.1 "numpy<2" torch scipy pygame hydra-core==1.3.2 dill==0.3.8 \
        termcolor tiktoken openai sqlalchemy opencv-python-headless pytest
    export SDL_VIDEODRIVER=dummy PYTHONPATH=$PWD/upstream/poe-world:$PWD/upstream/poe-world/OC_Atari:$PWD/upstream/poe-world/openai-hf-interface
    python upstream/poe-world/make_observations.py task=Pong debug_mode=True
    python upstream/poe-world/make_observations.py task=MontezumaRevenge debug_mode=True
    python experiments/shipped_models.py .
    python offline/netguard.py experiments/a0_accuracy.py --cell mr_random --method poe --out results/a0
    python experiments/a0_table.py

## Safety

PoE-World runs programs written by the LLM with `exec`. Run it in a container or a Kaggle notebook.
