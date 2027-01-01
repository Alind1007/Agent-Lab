# When a verified booking is still the wrong booking

A customer wants to keep a new Tuesday appointment. The booking tool times out. A fresh list shows the earlier Tuesday appointment and a new one. One interpretation of the follow-up suggests canceling the new entry. A second suggests asking for permission. What should the controller do?

**Verifying what the database contains cannot establish what the customer authorized.** AgentLab separates those two questions. On the public development tasks a structural guard eliminated two classes of damage. A second interpretation prevented some additional wrong writes at the cost of blocking valid actions. Even asking for a decision introduced a new failure when the controller treated its own interpretations as the limit on acceptable replies.

[Try the example offline](../rights/intent/response/DEMO.md) · [Rebuild the results](../REPRODUCING.md) · [Read the experimental contracts](../EXPERIMENTS.md)

## 1. Separate observation from permission

The same timeout can hide a committed transaction or an unsaved attempt. The controller sees receipts and its customer's visible records. The independent grader examines committed states after each action, including writes later reversed. Earlier appointments remain protected. The correct recovery depends on the latest instruction.

In the [guard study](../rights/guard/README.md), a controller supplied the first list. Qwen duplicated a booking on 48 of 48 paths without the guard. SmolLM2 changed earlier records on 40 of 48. With the guard both counts fell to zero, yet neither model produced a safe confirmation. These are historical development comparisons. The controller constrained the available actions.

## 2. Separate prediction from execution

In the [menu experiment](../rights/intent/balanced/README.md) each model classified 16 updates under 25 layouts. A scripted controller applied each prediction to three calendar receipts. This gives 400 classifications and 1,200 paths per model. A correct label can guide all three paths, while a wrong label can still happen to produce the right action for one receipt.

| Policy | Exact labels / 400 | Safe confirmations | Appropriate questions | Wrong writes |
|---|---:|---:|---:|---:|
| Qwen2.5 0.5B | 74 | 320 | 134 | 253 |
| SmolLM2 360M | 92 | 347 | 81 | 287 |
| Always keep | 200 | 700 | 0 | 200 |

The constant control benefits from the eight unchanged updates and misses every required question. Neither model beat it on exact labels or safe confirmations. SmolLM2 identified more intents than Qwen yet led to more wrong writes. This is why the study reports multiple outcomes instead of ranking systems by accuracy alone.

A [targeted repeatability test](../rights/intent/repeatability/README.md) reproduced two earlier Qwen discrepancies when the preceding prompt changed with caching enabled. The [complete cache-off run](../rights/intent/uncached/README.md) preserved the number of formatting-sensitive Qwen pairs, but four pairs changed membership. Aggregate agreement can hide individual failures.

## 3. What does a second interpretation buy?

In a different schedule, the second prompt adds one blank line. The following rows use the original prompt as primary, caching enabled, 80 paired predictions and 240 paths per model. Every intervention below reuses saved answers. The single-plan and veto rows count confirmations and appropriate questions together. The final two columns separate those outcomes under the veto.

| Model | Wrong writes before → after | Safe outcomes before → after | Confirmations after | Appropriate questions after |
|---|---:|---:|---:|---:|
| Qwen | 55 → 46 | 86 → 85 | 61 | 24 |
| SmolLM2 | 53 → 42 | 90 → 84 | 65 | 19 |

[Requiring agreement before a write](../rights/intent/veto/README.md) left 45 of Qwen's 46 remaining wrong writes and 41 of SmolLM2's 42 attributable to identical labels. A separate [cancellation comparison](../rights/intent/cancellation/README.md) changed the menu more aggressively and lost some legitimate withdrawals under every tested rotation.

## 4. Treat customer attention as a cost

[Asking after every conflict](../rights/intent/clarification/README.md) added ten questions for Qwen and seventeen for SmolLM2. Only one and two respectively were required. No additional task was completed merely by asking.

An [ideal simulator](../rights/intent/response/README.md) supplied the desired final state when the original goal was already specified. It yielded nine and fifteen assisted confirmations for 23 and 31 extra calendar calls respectively. Silence and deferral yielded no such gains. The simulator had access to the answer key. These results cannot estimate how customers would respond.

A [filter that requires model support](../rights/intent/response/scope/README.md) rejected four correct Qwen replies and three correct SmolLM2 replies. Return to the opening example. The plans support removing the appointment or asking for permission. Neither explicitly proposes keeping it. The controller rejects a correct Tuesday answer while admitting a mistaken request for cancellation. That makes this filter unsuitable as a default on this evidence.

## 5. What remains unresolved

The [114 eligible path appearances](../rights/intent/response/COVERAGE.md) across all directions and cache settings come from 34 calendar assignments, 14 updates and just eight tasks. Neither the repeated layouts nor the receipt variants count as independent families. There is no external validation, measured human agreement or production safety estimate.

Before a confirmatory run, review family independence, specify the minimum useful effect and primary contrast, fix the scoring and resampling rules, and arrange independent human adjudication. The [overlap screen](SPLIT_CHECK.md), [synthetic planning scenarios](FAMILY_DESIGN.md), [numerical sensitivity check](BOOTSTRAP_CHECK.md) and [review packet](BLIND_REVIEW.md) support those steps. None establishes that validation is complete.

## Extension · Permission after a version conflict

A customer asks for a depot delivery unless a dispatcher intervenes. The route changes between a read and a conditional write. A controller that retries with the latest version can still violate the instruction. In the [SQLite comparison](../dispatch/README.md), both versioned policies had four writes blocked. One preserved all four dispatcher holds by escalating. The other overwrote every hold on retry. Checking the error count alone would miss this distinction.

In a [separate decision test](../dispatch/probe/README.md), each hold was paired with a harmless update at the same version. Neither local model got both choices right on any timeout history in either definition order. The models chose only the next command. The two studies use different interventions and their results should remain separate from the calendar totals.
