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
