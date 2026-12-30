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
