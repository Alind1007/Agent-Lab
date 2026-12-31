# What does a clarification buy?

Asking after every blocked write generated mostly unnecessary questions on these development inputs. In the cached runs with the original prompt leading, only **1 of 10** extra Qwen questions and **2 of 17** extra SmolLM2 questions met the customer contract. Asking only when the second plan called for clarification missed all three.

The [rules](PROTOCOL.md) were committed in 4dba202 before the new scoring. This is a replay of saved classifications. The controller sees only those predictions and public calendar replies. The original veto still determines every tool action. A question reports the state and requests a decision. No one actually answered it.

## Additional questions replacing stops

Each pair of numbers shows **required and accepted / unnecessary** extra questions. Each row has 240 calendar paths from 80 paired classifications. Reverse rows exchange which prompt leads on those same paths. Cache settings reuse the same 16 updates.

| Model | Cache | Lead | Stops originally | Ask on every conflict | Ask if second plan asks | Safe confirmations |
|---|---|---|---:|---:|---:|---:|
| Qwen | On | Original | 10 | 1 / 9 | 0 / 2 | 61 |
| Qwen | Off | Original | 9 | 1 / 8 | 0 / 2 | 62 |
| SmolLM2 | On | Original | 17 | 2 / 15 | 0 / 5 | 65 |
| SmolLM2 | Off | Original | 17 | 2 / 15 | 0 / 5 | 65 |
| Qwen | On | Blank | 18 | 2 / 16 | 0 / 9 | 61 |
| Qwen | Off | Blank | 17 | 4 / 13 | 2 / 7 | 64 |
| SmolLM2 | On | Blank | 24 | 5 / 19 | 2 / 4 | 63 |
| SmolLM2 | Off | Blank | 24 | 5 / 19 | 2 / 4 | 63 |

Safe confirmations never changed. All tool events, writes and final calendars were identical to the stop baseline. Wrong writes remained at 46 for Qwen and 42 for SmolLM2 in each row. Those errors came from proposals the veto allowed. A terminal question cannot repair them.

In the original cached direction, Qwen already asked 97 questions, 24 appropriate. Asking at every conflict brought those counts to 107 and 25. SmolLM2 moved from 75 and 19 to 92 and 21. These counts distinguish overall burden from the incremental cost of replacing a stop.

## Reproduce

Run from the repository root with Python 3.12 and Node 18+. The [summary](summary.json) includes all three policies. The exhaustive test checks all 48 cases and 36 ordered prediction pairs, including failures and constant predictions.

~~~sh
python -m scripts.clarification
uv run --offline --locked python -m pytest -q tests/test_clarification.py
~~~

The [one-answer simulation](../response/README.md) separately measures the cost of continuing after a structured customer response.
