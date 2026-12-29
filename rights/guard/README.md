# Public-history write guard · development protocol v1

Use only earlier customer bookings and the public tool history. Never modify an earlier ID. A recovery write requires a successful list, an unchanged set of earlier appointments, no prior recovery write attempt and one remaining call for verification after writing. Book only if no new record exists. Cancel or move only the single newly observed ID. This assumes isolated, consistent calendars. The guard does not interpret follow-up text. It can allow a cancellation that the customer never requested, or a booking on the wrong day.

## Stop at the first veto

Run `python -m agentlab_recovery.rights_guard` to replay the 192 previously collected episodes. Regenerate every public prompt until the first prohibited action, then stop without executing it or consuming further responses. Reject incomplete sources. Count at most one block per episode. This offline simulation preserves only unchanged prefixes and makes no prediction about a model's response to feedback. The 184 blocked prefixes produced no safe outcomes. One unblocked safe question remained. No duplicate or earlier-record change survived. Other mistakes remain possible.

## Fresh constrained choices

Before fresh collection, freeze one pass per model on all 48 assignments in the original schedule. Compare with the same model's saved controller-read arm. Keep the initial controller read, the seven recovery calls including that read, 16-token decision limit, seed, greedy decoding, model weights, runtime settings and grade. Apply the guard to both the displayed command menu and constrained decoder grammar. Leave all terminal actions available. No retries, extra prompts or controller-supplied claims. A removed option does not count as an observed veto.

Report matched gains and losses separately for confirmations and questions, protected-record changes, duplicates, verification after writes, and failures. Keep all assignments in denominators. Show keep, revise and timeout strata separately. The timeout subset overlaps the other two. This uses a historical comparison and eight reused development tasks. Neither transfer nor an isolated causal effect of the grammar can be inferred.

~~~sh
python -m agentlab_recovery.rights_mask smol runs/smol-mask.jsonl --server /path/to/llama-server --weights /path/to/smol.gguf
~~~

Use qwen and its pinned weights for the second model. Omit both optional flags for replay. Use a fresh output path for each collection.
