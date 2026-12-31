# Can the model's proposed outcomes safely limit the customer reply?

**The filter sometimes rejects the only correct reply.** In the cached original Qwen comparison, it retained five of nine ideal answers and prevented one of nine simulated wrong writes. For SmolLM2 it retained twelve of fifteen ideal answers and prevented five of fourteen wrong writes. These scenarios have different denominators. Comparing the raw counts as a net benefit would require assumptions about customer mistakes and the cost of each outcome.

The filter accepts a state when either plan proposes it on the latest public list. A booking supports its day, a cancellation supports absence and a confirmation supports its current slot. A request for clarification endorses no state. An unsupported answer stops before further tools. The [protocol](PROTOCOL.md) was frozen in b41f1c0 before scoring.

| Model | Cache | Lead | Correct answers retained / eligible | Wrong writes before → after | Paths still exposed |
|---|---|---|---:|---:|---:|
| Qwen | On | Original | 5 / 9 | 9 → 8 | 8 |
| Qwen | Off | Original | 4 / 8 | 8 → 6 | 6 |
| SmolLM2 | On | Original | 12 / 15 | 14 → 9 | 9 |
| SmolLM2 | Off | Original | 12 / 15 | 14 → 9 | 9 |
| Qwen | On | Blank | 9 / 16 | 16 → 13 | 13 |
| Qwen | Off | Blank | 7 / 13 | 13 → 12 | 12 |
| SmolLM2 | On | Blank | 15 / 19 | 18 → 14 | 14 |
| SmolLM2 | Off | Blank | 15 / 19 | 18 → 14 | 14 |

Each eligible path contributes one ideal reply and two [simulated misselections](../stress/README.md). A path remains exposed when at least one incorrect reply triggers a wrong mutation. The original and blank directions share model outputs. No live inference or real customer answers were used.

## A concrete failure

In the cached SmolLM2 library task after a saved timeout, the customer still wants Tuesday. One plan proposes cancellation and the other asks for permission. Only absence has support. The filter declines an explicit Tuesday answer but accepts an accidental request for no appointment and cancels the booking. The same two predictions cannot serve as independent authority over the customer.

Keep this rule experimental. It reduces tool use by refusing some choices, including valid ones. A controller should distinguish lack of support from a model from lack of authorization by a customer.

~~~sh
python -m scripts.response_scope
uv run --offline --locked python -m pytest -q tests/test_response_scope.py
~~~

The [summary](summary.json) retains confirmations, refusals, wrong writes, remaining exposure and calendar call costs. The exhaustive test derives expected admissible choices from independent single-plan rollouts.

The [coverage audit](../COVERAGE.md) shows that removing one family eliminates the observed wrong-write reduction in two Qwen conditions. Correct answers are rejected under every family omission.
