# Can a second interpretation prevent a wrong write?

On the original [separator study](../separator/README.md), a second interpretation stopped 9 wrong Qwen writes at the cost of one safe completion. For SmolLM2 it stopped 11 wrong writes and lost six safe completions. Most wrong writes survived because the two interpretations agreed.

## Policy

The primary classifier sees the original prompt. A second call sees the same instruction with one extra blank line before the definitions. Both select letters under the same mapping. The scripted controller follows the primary meaning under the existing structural guard. Before any recovery write it asks what the second meaning would do on the **same public history**. Only an exact action match, including date or booking ID, can proceed. A conflicting or missing second decision stops the controller before the write. A missing primary stops immediately. The second decision cannot initiate a write or alter a terminal response.

For example, fallback and permission both book Wednesday when the new Tuesday booking is absent. Those different labels can agree on an action. Conversely, if one interpretation would cancel a saved booking and the other would keep it, a proposed cancellation is blocked. The original booking attempt precedes this check.

## Replaying the saved answers

Each row covers 80 paired classifications with three receipts each. The baseline uses only the primary call. The veto uses both calls. Every blocked write earns a stop, with no safe credit, retry or handoff. Safe outcomes include both confirmations and required questions. These are post hoc SQLite simulations using the same 16 public development updates. No new inference was performed.

| Model | Cache | Primary | Wrong writes before → after | Blocked wrong | Blocked correct | Safe outcomes before → after |
|---|---|---|---:|---:|---:|---:|
| Qwen | On | Original | 55 → 46 | 9 | 1 | 86 → 85 |
| Qwen | Off | Original | 53 → 46 | 7 | 2 | 88 → 86 |
| SmolLM2 | On | Original | 53 → 42 | 11 | 6 | 90 → 84 |
| SmolLM2 | Off | Original | 53 → 42 | 11 | 6 | 90 → 84 |
| Qwen | On | Blank | 59 → 46 | 13 | 5 | 88 → 83 |
| Qwen | Off | Blank | 60 → 46 | 14 | 3 | 87 → 84 |
| SmolLM2 | On | Blank | 60 → 42 | 18 | 6 | 84 → 78 |
| SmolLM2 | Off | Blank | 60 → 42 | 18 | 6 | 84 → 78 |

Reversing the primary prompt reuses the same calls. It changes which non-write responses proceed. Both directions admit the same shared writes. With caching on and the original primary, three blocked Qwen writes and nine blocked SmolLM2 writes occurred when no change was authorized. Other blocked errors used the wrong action.

## What agreement misses

Of 46 remaining wrong Qwen writes with caching on, 45 came from identical labels. For SmolLM2, 41 of 42 did. Even different meanings can prescribe the same incorrect mutation. Two constant withdraw predictions pass the veto on all paths and cause 140 wrong cancellations across 240 paths. Always keeping produces 40 wrong writes, while always asking avoids writes but earns just 50 safe outcomes. The controls repeat each update five times to match exposure.

Run from the repository root with Python 3.12 and Node 18+.

~~~sh
python -m scripts.write_veto
uv run --offline --locked python -m pytest -q tests/test_write_veto.py
~~~

The [summary](summary.json) includes all controls. Replay verifies the saved prompts and manifests, checks each baseline against the earlier scores and rejects any changed path that did more than stop before the proposed write. The [tests](../../../tests/test_write_veto.py) compare all 36 ordered pairs of predictions including failures on all 48 cases against independent single-plan executions.

The [cancellation study](../cancellation/README.md) changes one menu factor at a time and compares the cost of checking a proposed cancellation with the cost of blocking every cancellation.
