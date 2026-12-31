# How much independent evidence is in the reply comparison?

The viewer's **114 paths** cover 34 of the 48 distinct calendar assignments, 14 of 16 customer updates and all eight fictional tasks. The same assignments can appear under both prompt directions, both cache conditions and both models. Of the 114 appearances, 78 ask to keep the new Tuesday booking. The original development design split keep and revise evenly.

An eligible path needs a disputed write and a concrete original target. These conditions select a subset of the original data. For example, a genuinely undecided customer cannot supply an answer from the existing key. A path count therefore measures opportunities for this intervention in the replay. It cannot estimate how often independent customers will need it.

## Remove one family at a time

Each family consists of two tasks and includes both unchanged and revised instructions. Remove all rows belonging to one family and recompute the [reply restriction](scope/README.md). Each range shows the smallest and largest counts among the four omissions. Lost correct replies and prevented wrong writes come from different answer simulations, so their counts should not be subtracted from one another.

| Model | Cache | Lead | Paths | Unique assignments | Unique updates | Tasks | Correct replies lost after omission | Wrong writes prevented after omission |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Qwen | On | Original | 9 | 9 | 7 | 6 | 3 | 0–1 |
| Qwen | Off | Original | 8 | 8 | 8 | 7 | 3 | 1–2 |
| SmolLM2 | On | Original | 15 | 15 | 11 | 7 | 1–3 | 3–4 |
| SmolLM2 | Off | Original | 15 | 15 | 11 | 7 | 1–3 | 3–4 |
| Qwen | On | Blank | 16 | 14 | 10 | 8 | 2–7 | 1–3 |
| Qwen | Off | Blank | 13 | 12 | 8 | 7 | 2–6 | 0–1 |
| SmolLM2 | On | Blank | 19 | 18 | 13 | 8 | 2–4 | 2–4 |
| SmolLM2 | Off | Blank | 19 | 18 | 13 | 8 | 2–4 | 2–4 |

**The filter rejected at least one correct answer in all 32 reduced comparisons.** The wrong-write reduction was less consistent. In the cached Qwen original direction, removing the uncertainty family eliminates the only prevented wrong write. In the uncached Qwen blank direction, removing the withdrawal family does the same. SmolLM2 retains some prevention under every family omission, but its two cache runs produced identical classifications.

This is an exploratory sensitivity check with no retraining or new predictions. These ranges are not confidence intervals. None of the families is held out. An independent evaluation needs new families selected before model collection, with eligibility and customer burden reported separately from overall task success.

## Reproduce

~~~sh
python -m scripts.response_coverage
uv run --offline --locked python -m pytest -q tests/test_response_coverage.py
~~~

The [JSON report](coverage.json) lists every deletion separately. Each task belongs to one family, so each path and each additive outcome must survive exactly three of the four deletions. The tests check that identity against the earlier results and check that duplicate paths do not inflate distinct assignment counts.
