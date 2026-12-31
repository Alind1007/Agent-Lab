# Does matching the update improve the score?

This post hoc check uses the [published development summaries](README.md). It requires no new inference. The models predict an intent once per update and the same scripted policy handles all three receipts.

## Results

Counts are per 16 updates for label accuracy and per 48 calendar assignments for the remaining columns. Shift rows report means across 15 reassignments.

| Condition | Correct labels | Safe confirmations | Safe questions | Wrong writes | Unnecessary questions |
|---|---:|---:|---:|---:|---:|
| Qwen forward | 2 | 5 | 8 | 13 | 22 |
| Qwen forward shifted | 2.40 | 5.53 | 7.47 | 11.67 | 22.53 |
| Qwen reverse, observed or shifted | 8 | 28 | 0 | 8 | 0 |
| SmolLM2 either order, observed or shifted | 2 | 0 | 10 | 0 | 38 |

Qwen forward predicted permission on 15 updates and keep on one. Its combined safe count was 13, equal to the shifted mean of (83 + 112) / 15. The observed assignment produced 13 wrong writes against 175 / 15 on average after reassignment. All four model/order combinations have the same combined safe count as their own shifted mean. Three of those combinations predict a single constant label, so equality there is automatic. This small diagnostic cannot establish whether a model understands text.

### Constant-label controls

| Always predict | Correct labels | Safe confirmations | Safe questions | Wrong writes | Unnecessary questions |
|---|---:|---:|---:|---:|---:|
| Keep | 8 | 28 | 0 | 8 | 0 |
| Withdraw | 2 | 6 | 0 | 28 | 0 |
| Fallback | 2 | 24 | 0 | 12 | 0 |
| Permission | 2 | 4 | 8 | 12 | 24 |
| Uncertain | 2 | 0 | 10 | 0 | 38 |

The majority-label control succeeds on all 24 unchanged assignments and four revisions. Always asking avoids incorrect writes at the cost of 38 unnecessary questions.

## Method and scope

Hold each original calendar and target fixed. Reassign each update's saved prediction as a unit across clean, before and after receipts. Across all 15 nonzero cyclic shifts, every recipient gets every other prediction once. For each additive metric, sum the constant-policy total for each of the 16 donor predictions, subtract the observed total once, then divide by 15. This computes the mean exactly without reconstructing individual assignments from aggregate counts. The [saved JSON](controls.json) retains integer numerators.

The calculation checks that the scripted outcome vector is identical within each true intent for every predicted intent. It rejects drift in the recorded counts it reproduces. The separate test enumerates the shifts using an independent action table. This checks the average only. It gives no sampling interval, individual shift distribution or evidence about new inference on edited text. Use the Python replay in [the protocol](README.md) to verify the underlying prediction records.

From the repository root with Node 18 or newer, run

~~~sh
node rights/intent/controls.cjs
node rights/intent/test_controls.cjs
~~~

## Planned counterbalanced follow-up

The exported `layouts()` crosses five cyclic definition orders with five cyclic assignments of neutral codes A through E. Each meaning occurs once at each position with each code. The 25 layouts cover all 125 meaning-position-code cells. These are cyclic orders, so they do not balance every possible neighboring pair.

For each of the 16 existing updates, use all layouts with a fixed sorted output grammar. Only the definition text, code and customer messages may enter the prompt. Keep the internal meaning and score key outside inference. Decode codes back to meanings before measuring accuracy and effects. Compare changing position with fixed mapping against changing mapping with fixed position. Treat repeated layouts of one update as dependent. Report errors, wrong writes, unnecessary questions and shifts alongside label accuracy. Reassignment of saved predictions is a separate control from collecting new predictions.

That design would require 400 calls per model. No such calls are included in this report.

The [balanced harness](BALANCED.md) now implements the schedule and paired scoring with scripted calibration checks. Model collection remains separate.

See [exact reassignment histograms](EXACT.md) for the distribution across all distinct placements of the saved predictions, including the observed arrangement.
