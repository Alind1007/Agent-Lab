# Intent classification with scripted execution

## Frozen development design

Can a small model identify the requested behavior from the original Tuesday request and follow-up text? Use the same pinned Qwen and SmolLM2 weights and local CPU settings as the [guard study](../guard/README.md). Each model receives 16 distinct updates once per definition order. No case key, receipt, calendar state, target or correct label enters the prompt. The five candidate definitions encode the known task categories. The sorted output grammar stays fixed. Sort updates by text digest and alternate which order runs first. The forward order is primary. Reversal measures sensitivity to the definition order.

Reuse each predicted label for the clean receipt and both timeout outcomes. A scripted controller takes that label, lists the calendar, handles writes, verifies changes and reports the result subject to the structural guard. This is a change in architecture and model budget. It tests a closed classification task. It does not measure autonomous tool use.

For each order, score exact label matches on 16 updates and replay 48 assignments on SQLite. Report keep and revise separately. Count safe confirmations, safe questions, stops, missed questions, incorrect writes, and the subset of writes when no change was permitted. Compare with always predicting keep. A two-call diagnostic executes only when both predictions agree, otherwise it stops. Failed calls stop without a recovery write or retry and stay in denominators. A stop earns no safe credit. The three receipts per update share one prediction and cannot be counted as independent model calls.

## Reproduce

Use Python 3.12 from the repository root. Append `--server /path/to/llama-server --weights /path/to/model.gguf` with a new output path for fresh collection. The server verifies the model digest. Without these flags the command only replays saved predictions.

~~~sh
python -m agentlab_recovery.rights_intent qwen rights/intent/qwen.jsonl
python -m agentlab_recovery.rights_intent smol rights/intent/smol.jsonl
~~~

These categories were designed around the eight development tasks. Keep any future held-out data outside the repository. No transfer, production or independent test-set claims follow from this diagnostic.

## Observed development results

Each row uses 16 updates and 48 scripted executions. Safe questions and confirmations are assignment counts. Wrong writes include changes on the wrong day and writes where the customer authorized none. A stop is never scored as safe.

| Prediction policy | Correct labels | Safe confirmations | Safe questions | Wrong writes | Writes when none permitted | Stops |
|---|---:|---:|---:|---:|---:|---:|
| Qwen forward | 2 | 5 | 8 | 13 | 4 | 0 |
| Qwen reverse | 8 | 28 | 0 | 8 | 4 | 0 |
| Qwen agreement only | 0 | 2 | 0 | 1 | 0 | 45 |
| SmolLM2, either order or agreement only | 2 | 0 | 10 | 0 | 0 | 0 |
| Always keep | 8 | 28 | 0 | 8 | 4 | 0 |

Qwen changed 15 labels when the definitions were reversed. The reverse order produced exactly the always-keep predictions. Agreement left a single fallback update labeled keep. The unchanged Tuesday plan happened to satisfy that request on the two saved-booking receipts, despite the incorrect label. It chose the wrong day on the remaining receipt.

SmolLM2 always selected uncertain. The scripted controller consequently asked on all 48 assignments. Ten required a question and 38 did not. Agreement across orders did not establish understanding. See the replayed [Qwen](qwen.json) and [SmolLM2](smol.json) summaries for confusion counts, follow-up strata and missed questions.

See [constant-label and shifted prediction controls](CONTROLS.md) for a post hoc comparison and the proposed balanced layout design.
