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

## Results on the selected development layouts

**SmolLM2 gained ten first-position choices. Qwen gained none.** Neither model lost a first-position choice. Both completed every call. The separator changed some answers for both models, with more wrong writes on the blank-line paths for each.

| Model | Different answers / 80 pairs | First in repeat | First with blank | Unchanged prompt differed from earlier run |
|---|---:|---:|---:|---:|
| Qwen | 19 | 0 | 0 | 2 |
| SmolLM2 | 21 | 0 | 10 | 0 |

The two Qwen discrepancies occurred despite the same prompt text and pinned decoding settings. The surrounding call sequence differed. This comparison cannot identify the source of drift or attribute every changed answer to the separator.

| Model and prompt | Exact / 80 | Safe confirmations | Safe questions | Wrong writes | Of which unauthorized | Unnecessary questions |
|---|---:|---:|---:|---:|---:|---:|
| Qwen repeat | 11 | 62 | 24 | 55 | 25 | 73 |
| Qwen blank | 17 | 66 | 22 | 59 | 30 | 62 |
| SmolLM2 repeat | 20 | 71 | 19 | 53 | 35 | 56 |
| SmolLM2 blank | 18 | 69 | 15 | 60 | 40 | 55 |

Each arm has 240 paths from the same 80 predictions across three receipts. Unauthorized here means a write when no mutation was permitted. Wrong writes also count a write of the wrong kind or on the wrong day. More exact labels did not guarantee fewer wrong writes.

### Which first letters were selected?

A post hoc count found all ten first-position selections were A. SmolLM2 selected the first option in 10 of 16 blank-line prompts with A first and 0 of 64 with another letter first. Five occurred with the blank arm presented first and five with it second. This suggests investigating a letter preference alongside position. The selected subset does not independently balance every combination of update, first letter and meaning.

Check directly from the ordered [SmolLM2 answers](smol/answers.jsonl) with Python from the repository root.

~~~python
from collections import Counter
from pathlib import Path
import json

rows = Path("rights/intent/separator/smol/answers.jsonl").read_text().splitlines()
hits = Counter()
for index, line in enumerate(rows):
    answer = json.loads(line)
    lines = answer["prompt"].splitlines()
    if lines[2] == "" and lines[3][0] == answer["code"]:
        hits[answer["code"], index % 2] += 1
print(hits)
~~~

Replay both [Qwen](qwen/summary.json) and [SmolLM2](smol/summary.json) from the frozen protocol in commit e85051c.

~~~sh
python -m scripts.separator qwen rights/intent/separator/qwen
python -m scripts.separator smol rights/intent/separator/smol
~~~

The [repeatability follow-up](../repeatability/README.md) reproduced both Qwen discrepancies with a changed predecessor and prompt caching enabled.
