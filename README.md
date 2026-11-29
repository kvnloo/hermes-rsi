# rsi

An [RSI-Anything](https://github.com/Gen-Verse/RSI-Anything) stop gate for Hermes. It learns your corrections from past agent transcripts with a [JEPA-Anything](https://github.com/Gen-Verse/JEPA-Anything) world model. When a code-editing turn is about to end without the kind of evidence you usually ask for, it shows the agent the two closest past corrections and the check that would have prevented them.

## How it works

| RSI step | Here |
|---|---|
| Learn | `hermes rsi extract / label / train` builds turns (ask, reply, tools, your next message) from the configured sources. An LLM judge labels corrections, and the world model learns to predict the latent of your next message. |
| Predict | At `pre_verify`, the sidecar predicts that latent for this turn. It returns the nearest past corrections, the failure mode, and that mode's evidence kind (`run`, `visual` or `lookup`). |
| Select | The gate fires only when no tool of that evidence kind ran after the last edit. |
| Evaluate | Every decision is logged. Sessions are split into arms by hash (`treat_fraction`), and `hermes rsi report` labels your next message in each arm. |
| Retain | `train` replaces the current model only if it does not regress on the frozen split (T1 retrieval). |

The plugin is stdlib-only. Torch runs in a sidecar venv under `plugin-data/rsi/`, which serves predictions over a unix socket. A missing or cold sidecar means no nudge, never a broken turn.

## Setup

```bash
hermes plugins enable rsi
hermes rsi setup                     # sidecar venv: torch, sentence-transformers, jepa-anything-core
hermes rsi extract && hermes rsi label && hermes rsi train
hermes rsi status
```

Sources are configured in `plugins.entries.rsi.settings.sources` as a list of `{type, path}` entries. The available types are `agentsview`, `hermes_state` and `jsonl`.

## Tool

`rsi_status` (toolset `rsi`) reads the live model card and the A/B decision log, read-only: model version, frozen-harness scores (T1/T2/T3) and per-arm stops, nudges and sessions. Optional `since_hours` limits the decision counts. It starts no training or GPU job.

Tests: `python3 -I -m unittest discover -s tests -v` (stdlib only).

## Measured (Nov 2026, 10,953 labeled turns; time split, 647 test turns, 219 corrections)

- 32-34% of human follow-ups to coding agents are corrections.
- T1 retrieval, measured as cosine between the retrieved past correction and what was actually said: jepa-mse 0.229 (seed sd 0.002), against 0.199 for the most central corrections, 0.152 for context kNN and 0.120 for random. Adding InfoNCE or session history made it worse.
- T2 failure mode, measured as top-1 accuracy over 10 modes: jepa-mse 0.320, against 0.237 for a context-kNN vote and 0.183 for majority.
- T3, predicting whether a turn gets corrected: AUC about 0.55 for every arm. That is why the gate keys on missing evidence, not on a risk score.
- Live UI edit test, 3 runs per arm: control looked at the result 0/3, treat 3/3, with reply length unchanged. On a task where evidence already existed, an unconditional nudge made replies about 5 times longer, so the gate now skips those.

## Developing

Plugin hooks load once per gateway process. `hermes plugins disable/enable` reloads them, but hooks that were already registered stay until `hermes gateway restart`. Test edits in a fresh profile. `PROF=<throwaway profile> scripts/e2e-ab.sh ui 1.0 3` runs the real-surface test. Set `HERMES_ROOT` if your Hermes home is not `~/.hermes`.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
