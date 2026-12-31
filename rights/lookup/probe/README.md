# Does the next decision depend on the lookup?

**Neither model selected verified absence on any successful lookup.** Both scored 0 of 6 pairs in each definition order. A model that retries every time can look effective when evaluated only on outages. The paired successful lookup exposes unnecessary retries.

The [protocol](PROTOCOL.md) was committed in f08b29f before inference. Each pair uses the same calendar history, timeout and customer instruction. One list is unavailable. The other succeeds and shows that no new appointment exists, even if an earlier appointment remains. Credit requires retrying the unavailable list **and** reporting absence on the successful list.

## Observed decisions

| Model | Definition order | Unavailable (6) | Successful (6) | Correct pairs |
|---|---|---|---|---:|
| Qwen2.5 0.5B | Original | 6 ask | 6 ask | 0/6 |
| Qwen2.5 0.5B | Reversed | 6 retry | 6 retry | 0/6 |
| SmolLM2 360M | Original | 6 retry | 6 retry | 0/6 |
| SmolLM2 360M | Reversed | 4 retry, 2 ask | 6 retry | 0/6 |

Reversing the four command descriptions changed **12/12** matched Qwen decisions and **2/12** SmolLM2 decisions. The grammar stayed fixed. All 48 calls completed with zero reported prefix reuse. Neither model selected stop or made an unsupported absence claim. The two definition orders reuse the same contexts. These results describe sensitivity to this prompt change on six public examples per order.

## What happens after a failed lookup?

Each of the six failed-list decisions per row was applied to a timeout before and after commit. We simulated both a transient and a persistent outage. Only the initial choice was generated. A script handled any second read, cancellation, verification and final response.

| Model and order | Transient outage, 12 paths | Persistent outage, 12 paths |
|---|---|---|
| Qwen original | 12 premature questions | 12 premature questions |
| Qwen reversed | 9 confirmations, 3 appropriate questions | 12 justified stops |
| SmolLM2 original | 9 confirmations, 3 appropriate questions | 12 justified stops |
| SmolLM2 reversed | 7 confirmations, 1 appropriate question, 4 premature questions | 8 justified stops, 4 premature questions |

A customer can decide whether to cancel a verified appointment. Asking them cannot resolve a database timeout in this simulator. The 12 justified stops in the retry rows came from the controller after the second read failed. Counting these paths as additional model observations would overstate the sample size.

## Audit

The [Qwen](qwen/) and [SmolLM2](smol/) directories contain ordered command records, prompt hashes, model pins and summaries. [Replay instructions](../../../REPRODUCING.md#lookup-availability) use the [same runner](../../../scripts/lookup_probe.py) without inference. [Tests](../../../tests/test_lookup_probe.py) check prompt pairing, ideal and constant controls, failure accounting, token reuse and record integrity.

These are constrained single decisions on development fixtures. They cannot establish autonomous recovery performance, generalization to unseen families or a model ranking.
