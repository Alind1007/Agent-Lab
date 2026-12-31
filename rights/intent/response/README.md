# What if the customer can answer once?

A veto stops before a disputed write. The [terminal study](../clarification/README.md) asked a question instead. Here the simulated customer can supply one desired final state. **Without an actionable answer, no extra task was completed.** The ideal simulator recovered nine Qwen confirmations and fifteen SmolLM2 confirmations in the original cached comparison.

This is a sensitivity calculation on saved development predictions. The [protocol](PROTOCOL.md) was committed in 903340c before scoring. The ideal simulator has the answer key and replies to every extra question for which the original request specifies a final state. This deliberately optimistic assumption says nothing about response rates, response quality or independent performance.

## Costs and outcomes

Each row replays 240 calendar paths on the same 16 updates. The table counts only questions added by the intervention. The two directions reuse the same pairs. The counts below separate successful confirmations from questions that correctly leave a decision open.

| Model | Cache | Lead | Extra questions | Ideal answers | Confirmations before → after | Extra tool calls |
|---|---|---|---:|---:|---:|---:|
| Qwen | On | Original | 10 | 9 | 61 → 70 | 23 |
| Qwen | Off | Original | 9 | 8 | 62 → 70 | 24 |
| SmolLM2 | On | Original | 17 | 15 | 65 → 80 | 31 |
| SmolLM2 | Off | Original | 17 | 15 | 65 → 80 | 31 |
| Qwen | On | Blank | 18 | 16 | 61 → 77 | 36 |
| Qwen | Off | Blank | 17 | 13 | 64 → 77 | 27 |
| SmolLM2 | On | Blank | 24 | 19 | 63 → 82 | 39 |
| SmolLM2 | Off | Blank | 24 | 19 | 63 → 82 | 39 |

Silence and explicit deferral both preserve the original question, incur zero extra calendar calls and leave confirmations unchanged. A deferral still costs one reply. The ideal simulator also leaves open every decision that explicitly requires clarification. No scenario prevented wrong writes already allowed by the veto. The [summary](summary.json) includes baseline and assisted counts, remaining questions, wrong writes and deferrals.

## How the controller acts

The simulator can return Tuesday, Wednesday or no new appointment. The controller only sees the reply and public history. It refreshes the list, refuses changed records and verifies any mutation with another list. If the answer already matches the calendar, one read suffices. A new booking or cancellation takes three calls. It cannot move an existing booking or act on a malformed answer. It never retries. Only a question replacing a blocked write can invoke this interaction.

Consider a timeout before a new Tuesday booking is saved. A proposed retry conflicts with a withdrawal prediction. A silent customer leaves an open question. With an explicit Tuesday answer the controller checks that nothing changed, books Tuesday once and lists to verify. A customer who actually intended withdrawal would experience that same action very differently. Structured answer quality matters.

## Reproduce

~~~sh
python -m scripts.response
uv run --offline --locked python -m pytest -q tests/test_response.py
~~~

The tests exercise all 1,728 case and prediction combinations plus changed calendars, failed writes, missing verification, deferral and invalid responses. No customer was contacted.

The [incorrect-selection stress test](stress/README.md) examines both alternative choices for each path where an ideal reply was possible.
