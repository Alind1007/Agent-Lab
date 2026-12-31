# Do identical prompts give repeatable decisions?

The [separator check](../separator/README.md) found two changed Qwen answers on unchanged prompts. This diagnostic deliberately includes those two prompts (zero-based balanced schedule indices 256 and 311) and two previously stable comparisons (257 and 326). The latter are the next repeat prompts with distinct predecessors in the two schedules. Both models get the same inputs. Selection is retrospective and unsuitable for estimating a population drift rate.

## Frozen comparison

For each target, first send the immediately preceding prompt from the balanced or separator schedule, then send the original target unchanged. Each request has its own context. Never concatenate a prior answer or any evaluator metadata. This recreates the last predecessor only. It does not reconstruct the full history.

Cross the two predecessor choices with request-level prompt caching off and on. For each combination, start a fresh pinned server, run all four pairs in the order above, then repeat that sequence in the same process. Repeat all four configurations with new processes. This yields eight process starts and 128 calls per model, including 64 predecessor calls. Record the runtime's reused and fresh prompt token counts to check the intervention. Keep the [balanced decoding settings](../BALANCED.md#local-collection-and-sqlite-validation).

Compare target answers holding every other factor fixed. Count swaps between passes in one process, between identical passes on fresh starts, between predecessor choices, and between cache settings. For the first three, split by caching. For cache changes, split by predecessor schedule. Each of eight comparisons has 16 dependent pairs per model. A failed predecessor or target excludes its pair from change counts and increments incomplete counts. No retries. Exact agreement under one configuration cannot guarantee repeatability on other machines.

Saved code strings follow start, cache (off then on), predecessor (balanced then separator), then pass, with pass changing fastest. A dash means an incomplete trial. Histogram keys give cache flag, predecessor and number of reused target tokens.

## Reproduce

Use Python 3.12, Node 18+ and the pinned local server and weights. Supply fresh output directories. To verify existing records offline, omit both flags and supply the corresponding run directory.

~~~sh
python -m scripts.repeatability qwen runs/rt-qwen --server /path/to/llama-server --weights /path/to/qwen.gguf
python -m scripts.repeatability smol runs/rt-smol --server /path/to/llama-server --weights /path/to/smol.gguf
~~~

## What changed?

Across 256 calls on 16 fresh server processes, all requests succeeded. The two previously changed Qwen answers changed again with the separator predecessor and caching enabled. All four targets were stable across repeated passes and fresh starts when the other settings stayed fixed.

| Target answers that differed | Qwen | SmolLM2 |
|---|---:|---:|
| Within process, cache off | 0/16 | 0/16 |
| Within process, cache on | 0/16 | 0/16 |
| Across process starts, cache off | 0/16 | 0/16 |
| Across process starts, cache on | 0/16 | 0/16 |
| Change predecessor, cache off | 0/16 | 0/16 |
| Change predecessor, cache on | 8/16 | 0/16 |
| Toggle caching, balanced predecessor | 0/16 | 0/16 |
| Toggle caching, separator predecessor | 8/16 | 0/16 |

The two rows with changes reuse the same eight affected target responses. They represent two selected prompts repeated four times each. None of the comparisons had missing pairs. See [Qwen](qwen/summary.json) and [SmolLM2](smol/summary.json).

With caching disabled the runtime reported zero reused tokens on all targets. With caching enabled Qwen reused 15 tokens after the balanced predecessor and 14 after the separator predecessor. SmolLM2 reused 16 in both settings. The counts alone cannot explain the internal numerical cause. These tests do not demonstrate that prior answers leaked into later prompts.

### Calendar consequences

This post hoc check runs the existing guarded SQLite controller once per distinct target and predicted meaning on each receipt. The classifier still selects only a letter. Review the [Qwen paths](qwen/effects.json) and [SmolLM2 paths](smol/effects.json).

- **Target 311** asks to finish a new Tuesday repair booking. Qwen selected D (keep) after the balanced predecessor or with caching off. All three receipt paths passed. With the separator predecessor and caching on, it selected E (withdraw). The controller canceled the new booking on both saved receipts and left it absent after an unsaved timeout. All three paths failed. The structural guard protected earlier appointments while still allowing the wrong change to the new one.
- **Target 256** asks for Wednesday only if the Tuesday fitting was never saved. Qwen moved from A (permission) to B (uncertain). Both choices asked correctly on the two saved receipts. On an unsaved timeout B asked unnecessarily instead of booking Wednesday.
- Targets 257 and 326 did not change. Consistency alone says nothing about whether a decision was correct.

For future order comparisons record actual prefix reuse and include a cache-off control. The result does not establish caching as the sole source of variation on other inputs. All observations use public development prompts.

### Offline replay

The protocol and runner were frozen in acd9f0b. Run from the repository root. Each record includes a prompt digest, configuration, observed code and token counts. Replay reconstructs every prompt from the original schedules. The verification command compares the regenerated summaries and paths against the saved files.

~~~sh
python -m scripts.repeatability qwen rights/intent/repeatability/qwen
python -m scripts.repeatability smol rights/intent/repeatability/smol
python -m scripts.repeatability_effects qwen
python -m scripts.repeatability_effects smol
~~~

The [full cache-off comparison](../uncached/README.md) repeats all 80 separator pairs per model and checks the identity of the affected pairs.
