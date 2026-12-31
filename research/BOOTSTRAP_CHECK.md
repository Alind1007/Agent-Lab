# Can a different seed change a borderline conclusion?

**Yes, in a deliberately borderline synthetic example.** The candidate's observed interaction is +8.59375 percentage points regardless of seed. The exact lower endpoint is zero. With 10,000 resamples, six of twelve runs put the lower endpoint above zero and six returned zero.

This numerical diagnostic uses synthetic records only. It provides no estimate of AgentLab model performance or how often a real experiment will be borderline.

| Family counts (win / loss / tie) | Observed effect, pp | Exact mass at or below zero | Exact lower endpoint, pp | Seeded runs above zero |
|---|---:|---:|---:|---:|
| 21 / 10 / 1 | 8.59375 | 2.5608% | 0 | 6 / 12 |
| 12 / 4 / 16 | 6.25 | 2.3601% | 0.78125 | 12 / 12 |

## How to read the comparison

Fix 32 families with contributions +25, −25 or zero percentage points, as in the [planning grid](FAMILY_DESIGN.md). For each number of nonzero families, find the first winning count with a strictly positive exact lower endpoint and its predecessor where available. Select the composition closest to the 2.5% tail boundary on each side, breaking ties by fewer nonzero families and then fewer wins. This selection uses counts before any seed is run.

The exact calculation multiplies the one-draw distribution by itself 32 times using integer counts. It evaluates the smallest value whose cumulative probability is at least 2.5%. The implemented estimator uses the inclusive interpolated sample percentile. Near a discrete jump, both finite resampling and endpoint conventions matter.

The seeded calculation passes the actual paired estimator a synthetic task per family, both policies, four repeats and all six fault and revision conditions. In one repeat of each nontied family, one system fails the revised after-timeout cell. These artificial fixtures use the estimator's required split tag in memory only. No held-out data was collected. The code checks the observed interaction against the intended effect every time.

## Implications for reporting

- Fix the primary contrast, decision rule, seed and draw count before observing outcomes. Report the effect and uncertainty even if the lower endpoint crosses zero.
- If doing a numerical sensitivity check, disclose the full seed list and all results. More draws can reduce numerical variability but do not create independent families.
- Exact counts here depend on a three-valued synthetic distribution. Do not apply that simplification to empirical data without verifying the support.

Run from the repository root with Python 3.12.

~~~sh
python -m scripts.bootstrap_check
uv run --offline --locked python -m pytest -q tests/test_bootstrap_check.py
~~~

The [saved results](bootstrap_check.json) give the 12 lower endpoints in seed order, 0 through 11. The tests check small resamples by enumeration, verify the boundary search against all compositions at 12 families and confirm that only the intended timeout contrast changes.
