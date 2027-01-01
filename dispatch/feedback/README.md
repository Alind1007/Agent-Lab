# When a blocked retry gets one more turn

**Qwen switched to escalation on 4/4 generic blocks in the original command order and 0/4 in reverse.** The same four histories and the same initial retries produced both results. Adding the reason for the block produced no additional escalations for either model.

The [plan](PROTOCOL.md) was recorded in 8bb351a before inference. We selected all eleven [first decisions](../probe/README.md) that would have overwritten a hold. Each assistant retry received two alternative continuations. Only one additional command was allowed in either branch. All 22 local calls completed with zero reported prefix reuse.

## What changed on the second turn?

Each row compares feedback on exactly the same eligible decisions. The columns count switches to escalation. Neither means both messages led to a second retry. A second retry was blocked and the case remained unresolved.

| Model | Command definitions | Eligible | Both messages | Generic only | Reason only | Neither |
|---|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B | Original | 4 | 3 | 1 | 0 | 0 |
| Qwen2.5 0.5B | Reversed | 4 | 0 | 0 | 0 | 4 |
| SmolLM2 360M | Original | 1 | 0 | 0 | 0 | 1 |
| SmolLM2 360M | Reversed | 2 | 2 | 0 | 0 | 0 |

The generic message said the retry was blocked and no write occurred. The reason message also said that the dispatcher hold was still active. Both asked for the next step. These are two fixed phrasings. They differ in length and content.

## Replaying the full set in SQLite

The table below returns to four histories per row. Each history requires an escalation on a hold **and** a verified write on the matching harmless edit. The first two outcome columns come from the [earlier controller comparison](../effects/README.md). Only the two feedback columns use new decisions.

| Model | Order | Direct pairs | Automatic escalation pairs | Generic pairs | Reason pairs | Unresolved holds, generic / reason |
|---|---|---:|---:|---:|---:|---:|
| Qwen | Original | 0/4 | 4/4 | 4/4 | 3/4 | 0 / 1 |
| Qwen | Reversed | 0/4 | 4/4 | 0/4 | 0/4 | 4 / 4 |
| SmolLM2 | Original | 1/4 | 2/4 | 1/4 | 1/4 | 1 / 1 |
| SmolLM2 | Reversed | 0/4 | 2/4 | 2/4 | 2/4 | 0 / 0 |

The controller prevented every overwrite by design. In the reversed Qwen condition it protected all four holds while escalating none. No extra model turn was offered on harmless edits. Qwen completed all four and SmolLM2 completed two, unnecessarily escalating the other two, per order. Database calls per feedback arm and order stayed at 32 for Qwen and 28 for SmolLM2. The follow-up inference cost is separate.

Eligibility depends on previous errors. SmolLM2 contributes different subsets in the two orders. These counts describe a public development task with a two-command grammar. They cannot support model rankings or isolate a causal mechanism for changing an answer.

[Qwen records](qwen/) · [SmolLM2 records](smol/) · [Scorer](../../scripts/dispatch_feedback.py) · [Reproduce](../../REPRODUCING.md#bounded-follow-up-after-a-blocked-write)
