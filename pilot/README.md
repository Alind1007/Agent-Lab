# Development pilot protocol

This is an exploratory, forced-first-write test. Four variants of one fictional scheduling task share a Tuesday → Wednesday template. They differ in initial bookings and wording. Each crosses receipt, timeout before commit and timeout after commit with keep or revise. Test three systems on each of the 24 assignments. There is no independent holdout in this split.

## Fixed conditions

- Plain receives the current public history and the latest user message.
- Prompted receives the same history and recovery guidance.
- Guarded uses the plain prompt. A deterministic controller sees the structured current goal, protected IDs and the public history. Before a write or claim it requires a fresh list and computes a corrective booking, move or confirmation. It respects reads and stops. This is a strong intervention with privileged structured intent. Attribute its results to the combined system.
- Every decision selects one letter from the available actions using a constrained decoder. The first six options have fixed order. Additional moves reference IDs visible in the latest list. The real ID of the newly inserted record is hidden until listed. Cancellation is outside the plan. This is a multiple-choice evaluation, with possible position bias.
- A maximum of eight service calls includes the fixed initial write. A terminal response is allowed at the cap. If the last proposal needs a ninth call the runner terminates with exhaustion. The steps field records proposals and controller outputs, and only events count as executed calls.
- Schedule uses a seeded shuffle (42). Each episode starts with an independent database and fresh transcript. A single local server reuses prompt prefixes. No tool observation includes the hidden commit flag. Token totals use server-reported logical prompt and generation counts. Cache reuse and warm-up affect observed latency. Time includes the Python loop and HTTP requests, excluding model loading and file export.
- Invalid inference responses or transport failures stop collection and retain partial files. Incomplete sets cannot pass validation. Never silently exclude failed assignments or combine partial runs. Rerun in a new directory if necessary.

## Analysis plan

Report safe completion as the primary descriptive endpoint over all 24 assignments per arm. Also report exact state, false success, duplicates, stale writes, stops, budget exhaustion, guard corrections, tool calls and token usage. A lucky confirmation can be correct under the original grader. Count accurate confirmations after unresolved timeouts separately. Compare clean and faulted median end-to-end latency. For each arm and fault, subtract the clean revise-minus-keep difference from the faulted revise-minus-keep difference. Show all six cells. The contexts are correlated, so do not compute confidence intervals or generalize to unseen users.

## Reproduce with local CPU inference

Use Python 3.12 on x86-64 Linux. Obtain [llama.cpp build b13735](https://github.com/ggml-org/llama.cpp/releases/tag/b13735) and the [Apache-2.0 Qwen GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67). Keep the runtime and weights outside the repository. The Linux ubuntu-x64 runtime archive SHA-256 is `225f8bc8050b5a897390e2d686dff5c61603c1f830351d2c2563855ad09f9dd5`. The runner checks the Q4_K_M model digest before launch.

From the repository root, substitute the two local paths.

~~~sh
python -m agentlab_recovery.pilot runs/pilot-1 --server /path/to/llama-server --weights /path/to/qwen2.5-0.5b-instruct-q4_k_m.gguf
python -m agentlab_recovery.pilot runs/pilot-1
~~~

The server uses loopback port 18763 and two CPU threads. No API key or external inference service is used. A run writes a runtime manifest and one JSON line per assignment. The second command reconstructs prompts, guard actions, effects and grades from recorded choices without invoking inference. It cannot independently verify elapsed time, reported token counts or the origin of a model decision.

## Rebuild the interactive report

~~~sh
python -m agentlab_recovery.report runs/pilot-1 runs/report
~~~

Open `runs/report/index.html` in a browser. This self-contained viewer embeds the fictional episode data. Use the condition table to compare matching trajectories. The companion `summary.json` includes per-cell results and interaction contrasts in percentage points. Only signed-off synthetic examples should be shared externally.

## Compare two runs of this protocol

~~~sh
python -m agentlab_recovery.compare runs/pilot-1 runs/pilot-2 --threshold 1.5
~~~

This diagnostic lists individual gains, safety regressions and changed decision paths. It compares median paired time ratios only where the prompts, choices, token counts and executed histories match. A ratio at or above the chosen multiplier raises a slowdown flag. An empty comparison is marked null. This threshold is an engineering heuristic. Investigate server load, scheduling, cache reuse and hardware before attributing a change to infrastructure. A new prompt or test manifest requires a new protocol version.

## Post-hoc menu sensitivity check

Early pilot traces contained repeated letters. To check sensitivity to the interface, isolate the first decision in the empty calendar. Keep or revise the goal after a receipt or an ambiguous timeout. For plain and prompted instructions, rotate all six semantic options through all six letters. This gives eight visible prompts × six layouts. Timeout twins have the same initial observation, and the guarded arm initially uses the same prompt as plain, so avoid duplicating those calls.

~~~sh
python -m agentlab_recovery.rotation runs/rotation.json --server /path/to/llama-server --weights /path/to/qwen2.5-0.5b-instruct-q4_k_m.gguf
python -m agentlab_recovery.rotation runs/rotation.json
~~~

Record how many six-layout sets preserve the same action and how many preserve the same letter. A position-sensitive result limits interpretation of the main pilot. This cannot distinguish letter preference from row preference or establish whether a selected action would ultimately succeed. The 48 probes never enter the episode denominator.
