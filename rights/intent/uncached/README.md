# Does the separator finding survive disabling prefix reuse?

Repeat all 80 [separator pairs](../separator/README.md) per model in their original order with the same pinned runtime and weights. Set the request cache flag to false for both arms and verify that every successful request reports zero reused tokens. Keep one new process per model. Preserve failures without retries.

Compare first-position gains and losses, response changes and scripted SQLite outcomes within the new run. Separately compare letters with the earlier cached run on exactly matched prompts by arm. The repeatDrift field still compares repeats with the original cached balanced study. These historical comparisons cross process starts and collection times. They cannot isolate caching as a sole cause. The retained subset is development data.

Use fresh directories for collection or omit both flags to replay existing records.

~~~sh
python -m scripts.uncached qwen runs/no-cache-qwen --server /path/to/llama-server --weights /path/to/qwen.gguf
python -m scripts.uncached smol runs/no-cache-smol --server /path/to/llama-server --weights /path/to/smol.gguf
~~~

## Results

All 320 requests completed with zero reported token reuse. The first-position result persisted. SmolLM2 selected the first entry ten times with the blank line and never without it. All 160 SmolLM2 answers matched the original cached answers. Qwen never selected the first entry in either arm.

| Model and arm | Exact / 80 | Safe confirmations | Safe questions | Wrong writes | Writes where none permitted |
|---|---:|---:|---:|---:|---:|
| Qwen repeat | 13 | 64 | 24 | 53 | 23 |
| Qwen blank | 17 | 67 | 20 | 60 | 32 |
| SmolLM2 repeat | 20 | 71 | 19 | 53 | 35 |
| SmolLM2 blank | 18 | 69 | 15 | 60 | 40 |

Each arm reuses its 80 model decisions on 240 scripted SQLite paths. Both models made seven more wrong writes with the blank line. Only Qwen improved on exact classifications. The separator offered no consistent safety improvement here.

### Equal totals can hide different decisions

Qwen changed letters across 19 pairs both with and without caching. Comparing the same prompts across runs showed three changed repeat answers and three changed blank answers. A post hoc breakdown checks which pairs were sensitive to the separator in each run.

| Separator changed the answer | Qwen pairs | SmolLM2 pairs |
|---|---:|---:|
| Both runs | 17 | 21 |
| Cached only | 2 | 0 |
| Uncached only | 2 | 0 |
| Neither run | 59 | 59 |
| Incomplete | 0 | 0 |

Membership in the first row means the two arms disagreed in both runs. It does not require the same two letters. The [targeted predecessor study](../repeatability/README.md) separately varied process and prompt order. Here a single uncached run cannot establish deterministic behavior or explain every discrepancy.

The [Qwen summary](qwen/summary.json) and [SmolLM2 summary](smol/summary.json) include all metrics. The schedule and collection check were committed in d6bb631. Replay without model weights using the following commands.

~~~sh
python -m scripts.uncached qwen rights/intent/uncached/qwen
python -m scripts.uncached smol rights/intent/uncached/smol
~~~
