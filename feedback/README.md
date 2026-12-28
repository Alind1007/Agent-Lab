# E4 · Reconsidering blocked actions

Freeze the 31 E3 vetoes (12 Qwen, 19 SmolLM2). Each gets two continuations in alternating order. Recreate the full calendar, public history and model proposal at the veto. Check the prefix against saved prompts and events. Do not execute the blocked action. Give exactly one additional model decision with generic rejection or a specific restatement of the goal and visible new bookings. Never supply a command. Continue with the original gate, eight-call limit and normal prompts. A second veto terminates. The original blocked decision costs inference but no service call.

Primary endpoint is safe completion conditional on the veto, paired by parent. Report wins, losses, concordant outcomes, false claims, duplicate effects, state correctness, new decisions, tokens, changed first retry and remaining stops. These are dependent branches, not new independent trials. Pre-existing successes, voluntary stops and exhausted episodes are out of scope. A controller can block an unsafe command without making the agent capable of repair. The intervention changes information and prompt length. Greedy decoding can still vary.

Run from the repository root. Substitute smol and its matching weights for the second collection. Omit both flags for offline replay. See the named study for the pinned runtimes.

~~~sh
python -m agentlab_recovery.feedback qwen runs/feedback-qwen.jsonl --server /path/to/llama-server --weights /path/to/qwen.gguf
~~~

## Review without running inference

~~~sh
python -m agentlab_recovery.feedback_report
python -m agentlab_recovery.explorer runs/study.html
~~~

Open the exported HTML and scroll to the feedback section. Select a model and vetoed request to inspect the shared observation and both alternative decisions. The read-only API exposes the same analysis at `GET /api/feedback/qwen` and `GET /api/feedback/smol`.

In the summary, calls include the common prefix. Additional calls exclude the prefix and terminal decisions. Token counts cover the continuation only. The first retry receives the rejection in its prompt. Subsequent decisions see public service history only. Repeated vetoes are a subset of stops. Report paired counts separately by model.
