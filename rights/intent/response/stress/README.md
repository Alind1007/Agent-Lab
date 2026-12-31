# What if the customer selects the wrong option?

The [ideal-answer simulation](../README.md) supplied the correct state every time. Keeping the intended outcome fixed, this stress check tries both other choices on every eligible path. It assumes an accidental selection. A genuine change of mind would require a different target and is outside this experiment.

**In the cached original direction, at least one accidental choice could cause a wrong write on all nine Qwen paths and 13 of 15 SmolLM2 paths.** These paths were selected because a disagreement blocked a write and an ideal answer was available. Most of the 240 paths per condition never entered this check.

## Exhaustive alternatives

| Model | Cache | Lead | Exposed / eligible paths | Mistaken choices | Wrong writes | Of which cancellations | Mismatch without write | Refusals | Extra calls to calendar |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen | On | Original | 9 / 9 | 18 | 9 | 2 | 7 | 2 | 36 |
| Qwen | Off | Original | 8 / 8 | 16 | 8 | 0 | 8 | 0 | 32 |
| SmolLM2 | On | Original | 13 / 15 | 30 | 14 | 6 | 8 | 8 | 58 |
| SmolLM2 | Off | Original | 13 / 15 | 30 | 14 | 6 | 8 | 8 | 58 |
| Qwen | On | Blank | 16 / 16 | 32 | 16 | 6 | 10 | 6 | 64 |
| Qwen | Off | Blank | 13 / 13 | 26 | 13 | 6 | 7 | 6 | 52 |
| SmolLM2 | On | Blank | 17 / 19 | 38 | 18 | 8 | 10 | 10 | 74 |
| SmolLM2 | Off | Blank | 17 / 19 | 38 | 18 | 8 | 10 | 10 | 74 |

Each mistaken choice led to a wrong write, a mismatched confirmation without a write, or a refusal. A wrong write also ended in a mismatched confirmation. A mismatch means the reported state differs from the **original requested outcome**. The report can be accurate about what is in the calendar. Rechecking the database cannot detect an incorrect selection by itself.

A saved Tuesday appointment illustrates the distinction. If the original goal was to keep it, choosing no appointment triggers a cancellation. Choosing Wednesday instead requires an unsupported move and the controller stops. The experiment assigns no probability to either choice. Repeated layouts and receipt variants are dependent.

Silence and deferral left the question open. Malformed choices stopped. None of these controls made an additional calendar change. The [protocol](PROTOCOL.md) was committed in 80ab7a0 before scoring. This was offline analysis with no new inference or customer interaction.

## Replay

~~~sh
python -m scripts.response_stress
uv run --offline --locked python -m pytest -q tests/test_response_stress.py
~~~

See the [machine-readable summary](summary.json). Tests also enumerate both saved and absent states across every eligible ordered prediction pair.

The [reply filter comparison](../scope/README.md) tests whether limiting accepted outcomes to those proposed by either plan helps, including how often that rejects an ideal answer.
