# Named-action development protocol

The earlier pilot changed decisions under cyclic menu rotations. Here we remove letter codes, directly constrain the next command and test two different CPU models on the same visible histories. Both support ChatML. The system prompt describes the tools and recovery guidance. A grammar allows complete commands such as `list`, `confirm Tuesday` and `move 3 Wednesday`. Move IDs come only from the latest observed list. There is no middleware correction.

## Fixed design before collection

Reuse the 24 prompted assignments from the development pilot with the same eight-call cap and snapshots. The order is shuffled with seed 42. Each model runs greedily, one CPU server at a time. It gets up to 16 tokens per action. Preserve every assignment including stops and exhausted trials. Never combine partial collections. Fail closed on invalid output.

Use exact safe completion over 24 as the primary outcome. Track correct final state, false confirmations, unsupported successes after timeout, duplicate effects, stops, exhaustion and tool calls. Compare matched gains and losses against the old prompted Qwen arm. Prompt format, token budget and decoding changed together. A difference cannot identify the isolated effect of removing letters. Quantization and model size differ across systems.

After each clean or pre-commit episode, reverse the five tool descriptions and query the original first step again without executing it. This gives 16 first-decision probes per model. Post-commit timeouts have an identical initial prompt to pre-commit timeouts. Count semantic changes and report the denominator. Two orders cannot establish order invariance. Keep these probes separate from the 24 outcomes.

No confidence intervals are justified for four correlated contexts. All cases are development data and have appeared in earlier experiments.

## Reproduction

Use the pinned llama.cpp runtime from [the first pilot](../pilot/README.md), the same Qwen Q4_K_M model and the [Apache-2.0 SmolLM2-360M-Instruct Q8_0 file](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/tree/593b5a2e04c8f3e4ee880263f93e0bd2901ad47f). The runner checks the model digest. Replace the paths below and use a fresh output path.

~~~sh
python -m agentlab_recovery.named qwen runs/qwen.jsonl --server /path/to/llama-server --weights /path/to/qwen.gguf
python -m agentlab_recovery.named smol runs/smol.jsonl --server /path/to/llama-server --weights /path/to/smol.gguf
~~~

Omit both flags to replay a collection without loading the model. The first JSON line records the settings, runtime and Git revision. Every following line contains an episode. A final reversed decision is a probe only. The eighth tool call can be followed by a terminal action or an unexecuted proposal blocked by the budget.

## Secondary diagnostic added after seeing Qwen

Count the eight pairs of pre- and post-commit timeout episodes for each system. Each pair has the same calendar and latest goal. Require identical public first replies and identical first prompt hashes. A pair succeeds only if both members pass the original grader. A correct guess in a single hidden state cannot pass the pair by itself. This descriptive robustness check does not establish that the policy explicitly reasoned about uncertainty. It does not change the primary labels.

## Review the evidence

From the repository root, replay both local model runs and the original prompted control, then export the comparison as a self-contained HTML file. These commands need only Python 3.12.

~~~sh
python -m agentlab_recovery.matched named/results
python -m agentlab_recovery.explorer runs/matched.html
~~~

The FastAPI viewer loads the same files once at startup. It never starts inference. Run it on loopback only.

~~~sh
uv run --locked --group dashboard uvicorn agentlab_recovery.explorer:create_app --factory --host 127.0.0.1 --port 8765
~~~

Open http://127.0.0.1:8765/ and switch between the timeout worlds. The read-only endpoints are `GET /api/summary` and `GET /api/cases/empty-after-Tuesday`. Replace the key with any calendar, fault and day combination in the report. The API accepts no file paths, credentials or model requests.

The exact commands executed live in the events array. A proposed ninth call is blocked. Reversed descriptions are never executed. Evidence replay checks internal consistency, including hashes of reconstructed prompts. It cannot prove the source of the recorded model outputs.

## Evidence gate follow-up

Freeze this exploratory intervention after E2. Run both models again using the same 24 assignments, prompts, seed and call cap. Omit the separate order probes. The controller knows the structured goal and original protected IDs. It passes reads and stops. If a claim or write lacks a fresh listing, substitute a list. With fresh evidence it permits a proposed claim or mutation only if it exactly matches the authorized next step, otherwise it stops. It can never generate a booking, move or confirmation for the model. This conservative rule can reject a valid alternative.

Report changes in safe episodes, timeout pairs, false confirmations, duplicates and stops together. Separate gate vetoes from model stops. Check initial prompt equality between versions and report first-choice mismatches. Never interpret fewer errors as success without measuring useful completion.

Add `--gate` to the two named collection commands using new output paths. Replay a gated file with `python -m agentlab_recovery.named qwen named/gate/qwen.jsonl --gate` or substitute smol. The decision field `selected` records the controller output before the call cap. Count only applied events as service calls.
