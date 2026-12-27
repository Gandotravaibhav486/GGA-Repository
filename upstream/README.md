# Vendored code

| Folder | Source | Commit | Licence |
|---|---|---|---|
| `poe-world/` | https://github.com/topwasu/poe-world | `b499fb16a60793840a8ad97b3739518c7505ca3a` | MIT |
| `poe-world/OC_Atari/` | https://github.com/topwasu/OC_Atari | `43b920b0` | MIT |
| `poe-world/openai-hf-interface/` | https://github.com/topwasu/openai-hf-interface | `58382122` | MIT |

Left out: OC_Atari's `models/`, `scripts/`, `docs/`, `tests/` and `snapshots/` (about 500 MB, not
imported by PoE-World), and the example image in `openai-hf-interface`. The first commit holds the files
exactly as published, so `git diff <first commit> -- upstream/` shows every change made here.
