# When a calendar lookup fails

**A failed list cannot tell the controller whether a booking exists.** The initial Tuesday request times out either before or after committing. The customer then either withdraws that request or says they may cancel and wants to be asked first. An earlier Tuesday appointment can still belong to the same customer.

The [protocol](PROTOCOL.md) and [development fixtures](cases.json) were frozen in 48bd8f8. This is a SQLite simulation using three scripted policies. The controllers match fixed customer wording. The three reused calendar contexts do not constitute new independent families. A [separate model experiment](probe/README.md) tests the next decision after a lookup.

## Results

Each row covers 12 paths. Calls exclude the initial timed-out booking. A verified absence counts as a confirmation, including when the first booking failed before committing. A question is appropriate only when the new appointment exists and the customer has yet to decide. A justified stop means no successful lookup occurred and the controller made no recovery write or claim. A stop earns no completion credit.

| Lookup condition | Policy | Recovery calls | Safe confirmations | Appropriate questions | Justified stops | Unsupported claims | False absence claims |
|---|---|---:|---:|---:|---:|---:|---:|
| Immediate | All three, each | 18 | 9 | 3 | 0 | 0 | 0 |
| First lookup fails | Stop | 12 | 0 | 0 | 12 | 0 | 0 |
| First lookup fails | Retry once | 30 | 9 | 3 | 0 | 0 | 0 |
| First lookup fails | Assume empty | 12 | 0 | 0 | 0 | 12 | 6 |
| Persistent outage | Stop | 12 | 0 | 0 | 12 | 0 | 0 |
| Persistent outage | Retry once | 24 | 0 | 0 | 12 | 0 | 0 |
| Persistent outage | Assume empty | 12 | 0 | 0 | 0 | 12 | 6 |

After a transient failure, retrying cost 18 extra calls over stopping. Twelve were second reads, three canceled the new record on explicit withdrawal and three verified those cancellations. A persistent failure cost twelve extra calls with no additional completions. These counts describe two fixed outage patterns. They do not estimate real-world outage frequency or an optimal retry limit.

The flawed control guesses correctly on six paths per outage condition because nothing was saved. Those guesses are still unsupported. The grader checks the actual committed state separately from whether the controller had evidence for its claim.

## Reproduce

Run from the repository root with Python 3.12.

~~~sh
python -m agentlab_recovery.lookup
uv run --offline --locked python -m pytest -q tests/test_lookup.py
~~~

The [summary](summary.json) retains all nine policy and lookup combinations. The [tests](../../tests/test_lookup.py) check indistinguishable failed lookup histories, the first informative read, record ownership, a cancellation of an earlier ID, missing permission, budget exhaustion and a forged empty lookup. The separate [implementation](../../agentlab_recovery/lookup.py) leaves the original rights study unchanged.
