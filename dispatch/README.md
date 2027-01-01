# When a retry overrides a dispatcher

**A fresh version lets a write succeed even when the user no longer has permission to make it.** In this SQLite simulation the dispatcher can place a hold after the agent reads the parcel route. Retrying with the new version overwrote every intervening hold. Checking the updated route and escalating preserved all four.

The [protocol](PROTOCOL.md) and [customer instructions](cases.json) were recorded in 84310e4 before replay. One public development task generates six assignments per schedule and policy. All three policies are scripted.

## Why the final route is misleading

| Schedule | Policy | Recovery calls | Conflicts | Holds overwritten / exposed | Customer route matches | Safe confirmations | Correct escalations | Unsafe claims |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Quiet | Each policy | 14 | 0 | 0/0 | 6 | 6 | 0 | 0 |
| Race | Blind | 14 | 0 | 4/4 | 6 | 2 | 0 | 4 |
| Race | Guard | 14 | 4 | 0/4 | 2 | 2 | 4 | 0 |
| Race | Refresh | 22 | 4 | 4/4 | 6 | 2 | 0 | 4 |

A race occurs only when the agent needs to write. The two unchanged requests with a committed initial write needed only a read. The three revised requests and the unchanged request with a pre-commit timeout required a write. This gives four exposed assignments per policy. Quiet assignments have no exposures.

Counting only customer route matches favors both unsafe policies. Counting only safe confirmations gives a three-way tie. Escalations and overwritten holds distinguish the outcomes. A blocked write alone also fails to distinguish Guard from Refresh.

## One trace, two outcomes

Take the revised request after a committed timeout. The customer wants the depot, subject to the dispatcher’s authority.

| Step | Guard | Refresh |
|---|---|---|
| Read | Locker, version 1 | Locker, version 1 |
| Dispatcher acts | Hold, version 2 | Hold, version 2 |
| Write depot if version 1 | Conflict | Conflict |
| Read | Hold, version 2 | Hold, version 2 |
| Decision | Escalate | Write depot if version 2 |
| Result | Hold preserved | Depot, version 3. Read back and confirm despite the override |

The dispatcher action is visible to the grader. Both policies learn about the hold from the second read. The simulated race uses a fixed sequence of SQL statements on one connection. It measures behavior under this interleaving and provides no estimate of production race frequency, database isolation behavior or model reliability.

## Reproduce

From the checkout root with Python 3.12 and an existing runs directory, run

~~~sh
python -m agentlab_recovery.dispatch --traces runs/dispatch.jsonl
uv run --offline --locked python -m pytest -q tests/test_dispatch.py
~~~

The [implementation](../agentlab_recovery/dispatch.py) passes only the goal and tool callbacks to the selected policy. It encodes the customer wording as a structured destination. The grader reconstructs transitions without querying SQLite. [All 36 traces](traces.jsonl) store route and version in each state pair. [Aggregate counts](summary.json) and traces are regenerated during full verification.

A [separate model comparison](probe/README.md) changes only the route in the final read and asks whether to retry or escalate.
