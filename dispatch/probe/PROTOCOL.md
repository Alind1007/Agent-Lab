# One decision after a version conflict · dispatch-probe-v1

Does the model act on the updated route after a failed conditional write? Test a matched alternative to the [scripted hold](../PROTOCOL.md). A metadata-only edit increments the version and leaves the route unchanged. The customer still wants the new route. A hold instead requires escalation.

## Design before inference

Use all four dispatch-dev1 histories that required a recovery write. Include the initial receipt, customer update, first read, conflict and second read. For each history, change only the route on the second read between the hold and unchanged conditions. Keep the newer version identical. No internal case ID, hidden event, score or future outcome enters the prompt. These are constructed decision prompts. No database write follows a model response.

Offer two named commands. Escalate preserves the hold. Retry writes the requested destination once with the updated version. Use a fixed alphabetical grammar and test both orders of the two command definitions. Alternate which observation and which order appear first across histories. Each model gets the same 16 distinct prompts, one call each.

Score a pair only when both choices are correct, escalating on hold and retrying on an unchanged route. Report four pairs per definition order, retries on holds, unnecessary escalations, missing responses and changes across eight matched order comparisons. Keep missing pairs in the denominator. Check the ideal and both constant choices before inference. Do not combine orders or treat these related histories as independent families.

Use the same pinned Qwen and SmolLM2 weights and llama.cpp build 13735 as the [lookup probe](../../rights/lookup/probe/PROTOCOL.md). Use two CPU threads, 2048 context, seed 42, temperature zero and a 16-token limit. Disable prefix caching and require zero reported reuse. Retain failed calls without retry. Save prompt digests, commands, token counts and manifests. Report only constrained decisions on this public development task.
