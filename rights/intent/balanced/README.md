# When the same request gets a different meaning

**Neither model chose the first definition in 400 calls apiece.** Every letter appeared first 80 times per model. SmolLM2 returned A in 278 calls, yet never when A came first. These results describe this particular prompt, grammar and pair of local models. They do not establish why the models avoided the first definition.

Each model saw 16 fictional updates under 25 layouts. We changed the order of the five definitions and the letters assigned to them independently. Only a single letter was generated per call. A fixed controller interpreted the selected meaning and handled the calendar. See the [design, controls and collection commands](../BALANCED.md).

## The two accuracy rankings disagree

| Policy | Exact / 400 | Safe confirmations | Safe questions | Wrong writes | Unnecessary questions |
|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B | 74 | 320 | 134 | 253 | 358 |
| SmolLM2 360M | 92 | 347 | 81 | 287 | 281 |
| Always A | 80 | 310 | 90 | 300 | 310 |
| Always keep | 200 | 700 | 0 | 200 | 0 |

SmolLM2 matched 18 more labels. Qwen produced 26 more safe outcomes when confirmations and appropriate questions count equally. SmolLM2 produced more safe confirmations alone. Of the wrong writes, 121 for Qwen and 188 for SmolLM2 occurred where no change was permitted. Qwen missed 116 required questions and SmolLM2 missed 169. Both models completed all calls with zero stops.

Each prediction contributes three paths, for 1,200 per policy. One incorrect classification can yield the correct action on some receipts. For example, keeping Tuesday satisfies a fallback request when Tuesday already exists. After an unsaved timeout, the same choice books the wrong day. The always-keep control benefits from eight of the sixteen updates retaining Tuesday. It misses every required question.

## Which menu change mattered?

| Model | Meaning changed after moving definitions / 800 | Meaning changed after reassigning letters / 800 | Selections by position 1–5 |
|---|---:|---:|---|
| Qwen | 590 | 546 | 0, 52, 125, 95, 128 |
| SmolLM2 | 405 | 664 | 0, 68, 74, 134, 124 |

There were zero incomplete pairs. Every pair holds the update and one menu factor fixed. Pairs share calls. These 800 contrasts per factor are dependent observations on the same eight tasks.

## Reassigning prediction blocks

| Model | Exact | Shift range | Safe outcomes | Shift range | Wrong writes | Shift range |
|---|---:|---:|---:|---:|---:|---:|
| Qwen | 74 | 51–68 | 454 | 381–418 | 253 | 248–273 |
| SmolLM2 | 92 | 82–97 | 428 | 404–444 | 287 | 283–300 |

Qwen exceeded every nonzero cyclic shift on exact labels and safe outcomes, while some shifts produced fewer wrong writes. SmolLM2 fell inside all three ranges. Each of the 15 shifts keeps a donor update's 25 predictions together and assigns them to a different update. This is a descriptive check against selected reassignments. It supplies no independent test set, significance estimate or evidence of transfer.

## Verify and explore

From the repository root with Python 3.12 and Node 18+, replay [Qwen](qwen/summary.json) and [SmolLM2](smol/summary.json) and export a self-contained HTML comparison.

~~~sh
python -m scripts.balanced_replay qwen rights/intent/balanced/qwen
python -m scripts.balanced_replay smol rights/intent/balanced/smol
python -m scripts.balanced_view runs/layouts.html
~~~

Open the new file locally. Expand an update and follow a row to see different letter assignments. Follow a column to see different definition orders. Expand the prompts to check the exact inputs behind individual decisions. The viewer refuses to overwrite an existing file.

The answers contain only public development prompts and constrained letters. Manifests record settings and digests. Collection used the schedule at aa5da38. The adapter committed in a9e7894 includes additional invalid-response handling added during collection. All recorded answers passed validation. The verification command checks both manifest digests, regenerates metrics from SQLite and compares them with the symbolic scorer.

## Does agreement help at equal coverage?

This post hoc comparison reuses the same calls. For each pair, execute only when both decoded meanings agree. Otherwise stop on all three receipts. Each row has 800 pairs and 2,400 paths. Each call participates in four pairs within a contrast. A stop earns no safe credit.

| Model and change | Accepted pairs | Stopped paths | Safe outcomes | Random expectation | Wrong writes | Random expectation |
|---|---:|---:|---:|---:|---:|---:|
| Qwen, order | 210 | 1,770 | 282 | 256.4 | 123 | 131.4 |
| Qwen, letters | 254 | 1,638 | 363 | 345.4 | 147 | 158.4 |
| SmolLM2, order | 395 | 1,215 | 420 | 423.0 | 270 | 279.0 |
| SmolLM2, letters | 136 | 1,992 | 174 | 147.0 | 86 | 96.2 |

For each update and fixed menu factor, the five responses yield ten pairs. Match the number of accepted pairs in that block, drawing a valid response uniformly from those five for each acceptance. Calculate the expectation directly. The saved numerators use a denominator of 60 to support one through five valid calls. When none are valid, both policies stop throughout that block.

Agreement produced fewer wrong writes than the matched expectation in all four comparisons. It also stopped on more than half the paths in every comparison. SmolLM2 under rotated orders lost three safe outcomes against the matched expectation. The results do not justify using agreement as permission to write. For example, even after requiring agreement across letter assignments, SmolLM2 caused 63 writes where none were permitted.

Regenerate [Qwen](qwen/agreement.json) and [SmolLM2](smol/agreement.json) with the following commands.

~~~sh
python -m scripts.balanced_agreement qwen
python -m scripts.balanced_agreement smol
~~~

## Follow-up

The [paired separator experiment](../separator/README.md) added one blank line before the first definition. SmolLM2 sometimes selected the first entry after the edit, exclusively when it was labeled A. Qwen continued to avoid that entry.
