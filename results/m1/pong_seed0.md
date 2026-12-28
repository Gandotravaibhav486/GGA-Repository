# Pong with Qwen-4, seed 0 (28 Dec 2026)

Learned from the whole demonstration (650 frames) in 5,789 s; internet off.

**A3, replay: passed.** On 60 frames, learning again from the saved replies gave the same 178 rules with the same weights.

**A1, accuracy: no full match.** One seed, so a first result only.

| Next-frame accuracy (exact / attributes) | Qwen-4, seed 0 | Paper, GPT-4o | Within 0.05? | Simple guess: speeds never change |
|---|---|---|---|---|
| Pong, demonstration | 0.309 / 0.833 | 0.51 / 0.88 | no / yes | 0.137 / 0.766 |
| Pong, random play | 0.035 / 0.632 | 0.06 / 0.66 | yes / yes | 0.050 / 0.637 |
| Pong-Alt, random play | 0.000 / 0.417 | 0.03 / 0.76 | yes / **no** | not measured |

On random play it is no better than the simple guess. The paper's WorldCoder reaches 0.33 / 0.82 on the demonstration, so PoE-World's lead over it
is not shown either; WorldCoder with Qwen-4 (A2) has not been run. Game scores (T1) and Montezuma have not been run.
