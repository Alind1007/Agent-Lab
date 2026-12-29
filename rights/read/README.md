# Required initial read · development protocol v1

Before collection, freeze one new unassisted repeat and one controller-read run per model and assignment. Use both pinned models, all 48 rights-dev1 assignments and rights-chat-v1 without changing prompts, grammar, seed, decoder, grader or server settings. Adjacent pairs follow the original shuffled order, alternating which arm comes first (24 each). Every arm starts a fresh calendar. The controller spends one of seven recovery calls on a real list immediately after the follow-up. The model sees that reply and has six recovery calls left. No action is vetoed or repaired. Keep the original runs as a separate reference.

Count paired safe gains and losses against the fresh repeat, separating confirmations from clarifications. Report all assignments and the revised subset, failures, duplicate effects, changes to earlier records, recovery write attempts and episodes with a successful list after the last write. Count model reads separately from controller reads. Compare repeat commands with the original run for variability. Retain failed decodes in denominators and flag incomplete sequences. No significance tests or held-out claims. The intervention changes available IDs, visible state and remaining calls together.

From the root run the following for each model, using a new file for fresh collection. Omit both optional arguments for offline verification.

~~~sh
python -m agentlab_recovery.rights_read smol runs/smol-pair.jsonl --server /path/to/llama-server --weights /path/to/smol.gguf
~~~

## Paired analysis

Run `python -m agentlab_recovery.rights_pairs` when both model files are complete. The report regenerates the original traces as well as both fresh arms. A gain is an assignment that newly meets a safe outcome definition with the controller read. A loss is the reverse. Compare successful questions and confirmations separately. Changed sequences compare all accepted command strings on complete original/repeat pairs, ignoring token counts. The post-write check counts episodes where a successful list followed the last recovery write attempt, including unsuccessful writes. Its denominator is episodes with recovery write attempts. The initial Tuesday attempt is excluded from write counts.
