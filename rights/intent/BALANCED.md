# Separating output-code preference from definition order

This is a development harness and a set of scripted checks. No fresh model outputs are included. The [previous study](README.md) changed definition order while retaining named outputs. The new design uses neutral codes and varies the mapping independently.

## Reproduce with Node 18 or newer

Run from the repository root. The first command prints the [expected scripted results](scripted.json). The second emits one JSON object per inference request to standard output. It makes no network calls.

~~~sh
node rights/intent/test_balanced.cjs
node rights/intent/balanced.cjs prompts
~~~

Each request contains only `text` and a sorted array of allowed `commands`. Keep evaluator metadata out of inference. For each response, save one JSON line with `prompt` equal to the exact request text and `code` equal to one uppercase letter A through E. Use JSON null for a failed call. Preserve all 400 rows and their order. Keep working files under ignored `runs/`. The scorer rejects altered prompts, skipped or extra rows, unexpected codes and reordered records.

~~~sh
node rights/intent/balanced.cjs score < runs/answers.jsonl
~~~

Prompt equality checks alignment only. This interface cannot attest model identity, runtime or provenance. Before collecting new evidence, use a pinned local adapter with model digest verification and a separate run manifest. Do not use the privileged scripted checks as model data.

## Design

Each of the 16 updates appears once per round for 25 rounds. Cyclic rotations cross five definition orders with five mappings of meanings to output letters. For every update, each meaning occupies each position with each code exactly once. The output grammar always stays in alphabetical order. Sorting updates and using a stride of seven through the 25 layouts makes the schedule reproducible. Adjacent definition pairs are not fully counterbalanced.

For each update, compare all ten unordered pairs of positions at each of five mappings. Repeat for mappings at fixed order. Each contrast contains 16 × 5 × 10 = 800 pairs. Count a change only when the decoded meanings differ, regardless of the emitted letters. The denominator for a change rate is `pairs - incomplete`. A failed response removes four comparisons per contrast when all other calls succeeded. Always show the incomplete count.

For calendar diagnostics the [existing JavaScript checker](../audit.cjs) executes the predicted decision table symbolically against three receipts per prediction. These 1,200 scored paths per policy reuse eight fictional tasks. Report stops on failed calls separately. The paths are neither independent samples nor additional model calls. This is a narrow diagnostic of the scripted policy and still requires comparison with SQLite before interpreting new model results.

## Why accuracy alone is insufficient

| Scripted policy | Correct / 400 | Order changes / 800 | Mapping changes / 800 | Wrong writes / 1,200 | Unnecessary questions / 1,200 |
|---|---:|---:|---:|---:|---:|
| Privileged correct intent | 400 | 0 | 0 | 0 | 0 |
| Always output A | 80 | 0 | 800 | 300 | 310 |
| Always choose first definition | 80 | 800 | 0 | 300 | 310 |
| Always ask | 50 | 0 | 0 | 0 | 950 |
| Always keep | 200 | 0 | 0 | 200 | 0 |

The fixed-code and first-definition controls have identical accuracy and aggregate harm counts. Their paired changes identify the different shortcuts. The constant-meaning policies show why stability alone cannot count as understanding. No held-out examples or claims of generalization are part of this exercise.
