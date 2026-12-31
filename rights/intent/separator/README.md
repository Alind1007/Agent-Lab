# Does a blank line change first-position selection?

Both models avoided the first definition in the [balanced development study](../balanced/README.md). This follow-up tests one formatting change. Use the same local settings and collect fresh paired answers. The primary contrast is the number of pairs gaining a first-position choice minus the number losing one. Also count any code change, incomplete pairs and drift between the original saved answer and its fresh repeat. Report exact labels and scripted SQLite outcomes separately by arm. No retry or replacement for failed calls.

Select five layouts per update using zero-based alphabetical update rank. Retain a layout if its mapping equals the sum of its order and rank modulo five. Each definition and letter appears first once per update. Selection uses no predictions or targets. Retain original schedule order and keep pairs adjacent. Put the repeat first when rank plus order is even, otherwise put the blank first. Each model gets 40 pairs in each direction. The only change is one additional newline immediately before the first definition.

These 80 pairs per model are a dependent development subset. A result can identify sensitivity to this particular separator, without isolating a general cause or testing all 25 layouts.

## Reproduce

Use the [pinned weights and runtime](../BALANCED.md#local-collection-and-sqlite-validation). Use a fresh directory for each run. Omit the two flags and point to an existing run directory for offline replay.

~~~sh
python -m scripts.separator qwen runs/sep-qwen --server /path/to/llama-server --weights /path/to/qwen.gguf
python -m scripts.separator smol runs/sep-smol --server /path/to/llama-server --weights /path/to/smol.gguf
~~~
