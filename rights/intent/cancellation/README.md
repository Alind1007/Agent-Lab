# Checking cancellations with a second menu

Would a second rendering of the same request catch mistaken withdrawals without blocking every legitimate cancellation? The [earlier veto](../veto/README.md) left many wrong writes when two nearly identical prompts agreed. Here we vary the menu, focusing only on cancellation.

**Both models originally completed 24 of 100 required cancellations.** Reassigning letters by one step preserved 14 of those 24 for Qwen and 8 for SmolLM2. It reduced wrong cancellations from 62 to 8 and 128 to 8 respectively. Blocking every cancellation would lose all 24 valid ones for each model. No tested check kept all the valid cancellations.

## Every tested setting

Each entry shows **wrong / valid cancellations executed**. Lower is better on the left, higher on the right. The baseline still uses the original structural guard.

| Cancellation rule | Qwen | SmolLM2 |
|---|---:|---:|
| No second check | 62 / 24 | 128 / 24 |
| Block every cancellation | 0 / 0 | 0 / 0 |
| Rotate definitions by 1 | 2 / 4 | 64 / 8 |
| Rotate definitions by 2 | 12 / 6 | 42 / 6 |
| Rotate definitions by 3 | 12 / 6 | 42 / 6 |
| Rotate definitions by 4 | 2 / 4 | 64 / 8 |
| Reassign letters by 1 | 8 / 14 | 8 / 8 |
| Reassign letters by 2 | 4 / 10 | 22 / 8 |
| Reassign letters by 3 | 4 / 10 | 22 / 8 |
| Reassign letters by 4 | 8 / 14 | 8 / 8 |

The grid includes all five rotations of each factor. Stepping by 1 and 4 traverses the same pairs in opposite directions, as does stepping by 2 and 3. Matching totals are therefore expected. These are dependent comparisons. Choosing a preferred rotation from these numbers would require independent validation.

## What the check costs

- Each row uses the [balanced study](../balanced/README.md) with 400 primary predictions per model and 1,200 replay paths. Exactly 100 paths require cancellation. The initial policy already misses 76. With one-step letter reassignment, 86 remain unresolved for Qwen and 92 for SmolLM2.
- After the public list, only a proposed cancellation needs another interpretation. That means 86 second checks for Qwen and 152 for SmolLM2 per 1,200 paths under each alternative-menu policy, counting each path separately. Neither baseline needs one. The analysis reuses saved decisions, so it made zero fresh calls. It does not reproduce an online request sequence or measure latency.
- Each check decodes the alternative letter according to its own menu. The controller stops unless both plans cancel the same ID on the same public history. All other actions are unchanged. Stops prevent writes and earn no safe credit. One-step reassignment reduces safe outcomes from 454 to 444 for Qwen and 428 to 412 for SmolLM2.
- A policy that always predicts withdrawal would pass every menu comparison and still cancel incorrectly on 700 paths. A policy always returning A would pass every order change yet lose all 20 valid cancellations after remapping. These scripted controls illustrate how sensitivity to the menu affects the veto.

The [summary](summary.json) includes unresolved requests, stops, executed and blocked cancellations, safe outcomes and missing second decisions. Reproduce from the repository root with Python 3.12 and Node 18+.

~~~sh
python -m scripts.cancellation
uv run --offline --locked python -m pytest -q tests/test_cancellation.py
~~~
