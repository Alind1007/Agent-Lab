# Exact reassignment of saved intent predictions

Does pairing the recorded predictions with the actual customer updates give more safe outcomes than other pairings of the same predictions?

**Qwen forward scored 13 safe outcomes out of 48.** Of the 16 distinct assignments of its predictions, eight scored higher, two tied and six scored lower. The other three model/order conditions were constant. There is only one distinct assignment of each constant vector.

| Safe outcomes per 48 calendar cases | Assignments of Qwen forward labels |
|---:|---:|
| 9 | 2 |
| 10 | 2 |
| 12 | 2 |
| 13 | 2 |
| 15 | 8 |

The observed score equals the mean, but the counts are uneven. The observed 13 wrong writes were at the high end of the range of 11 to 13. Four writes occurred where the customer authorized none in every assignment. These are separate marginal counts. They do not show that the same four individual bookings were affected.

## Why the calculation is small

The 16 Qwen forward predictions contain 15 permission labels and one keep label. The location of that one keep prediction determines the entire assignment. Under constant permission the scripted controller gets 12 safe outcomes. Placing keep on one of the eight unchanged requests adds three safe confirmations. Placing it on one of the two conditional permission requests loses all three previously safe outcomes for that update. The independent test checks those changes for every intent type.

Reassign predictions across the 16 distinct texts. Keep the clean receipt and both timeout receipts for each text together. Each distinct assignment of labels receives equal weight and includes all 48 calendar cases. The observed arrangement is included. The [earlier shift analysis](CONTROLS.md) excluded the identity and reported means. For any additive metric, the mean of all distinct assignments equals the mean of the identity and the 15 nonzero shifts together. The test checks this equality without rounding.

The scoring code checks that updates of the same true intent have identical outcomes for each predicted label. This permits the use of the published confusion counts. The calculation refuses to enumerate more than 10,000 assignments. It does not reconstruct an individual prediction log, estimate the probability of an outcome in production, or establish statistical significance. The eight fictional tasks share a simulator and the data were already inspected. The calendar controller is scripted.

## Reproduce

From the repository root with Node 18 or newer, run

~~~sh
node rights/intent/exact.cjs
node rights/intent/test_exact.cjs
~~~

The [saved histograms](exact.json) give the number of distinct label assignments for each metric value. No model calls are needed. Reproduce the underlying classification summaries separately using the [intent protocol](README.md).
