# Planning an independent family comparison

**No sample size has been selected.** The [development coverage audit](../rights/intent/response/COVERAGE.md) found only four task families. This planning exercise asks how many *new independent families* might be needed under hypothetical effects. It reads no observations. None of the assumptions below is an estimate from the benchmark.

## What a positive result means here

Use the [paired interaction](../EXPERIMENTS.md#future-held-out-inference) for one specified timeout. Within a family, compare revised versus unchanged safe completion under timeout and under clean execution, then compare that interaction between systems. Average within each family and give families equal weight. A positive value favors the candidate on this relative change. It does not establish better absolute safety.

For planning only, suppose every independently sampled family contributes −25, 0 or +25 percentage points. Let the tie probability be t and the desired mean be d percentage points. Wins have probability ((1 − t) + d/25)/2 and losses take the remainder after ties. For example, a mean of five points and 20% ties implies 50% wins and 30% losses. At 50% ties the same mean implies 35% wins and 15% losses. Varying ties at fixed mean changes the variance.

## Chance of a positive lower endpoint

Values are percentages of hypothetical studies where the lower endpoint of a two-sided 95% family percentile bootstrap interval exceeds zero. The first two rows show false positive rates **in the positive direction only**. Values round to one decimal place.

| Mean effect | Ties | 8 families | 16 | 32 | 64 | 96 | 128 | 160 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 pp | 20% | 4.0 | 2.9 | 2.2 | 2.2 | 2.3 | 2.3 | 2.4 |
| 0 pp | 50% | 5.5 | 2.2 | 2.4 | 2.3 | 2.2 | 2.3 | 2.3 |
| +5 pp | 20% | 12.8 | 15.4 | 22.7 | 41.8 | 58.1 | 71.3 | 80.8 |
| +5 pp | 50% | 20.2 | 18.1 | 35.5 | 61.9 | 79.6 | 90.1 | 95.2 |
| +10 pp | 20% | 31.6 | 47.2 | 73.2 | 96.0 | 99.5 | 100.0 | 100.0 |
| +10 pp | 50% | 55.6 | 68.7 | 95.2 | 99.9 | 100.0 | 100.0 | 100.0 |

At +5 points the first **tested** size reaching 80% is 160 with 20% ties and 128 with 50% ties. With just eight families the positive false alarm probability exceeds the nominal 2.5% tail in both scenarios. Small discrete samples can produce nonmonotone results. These examples are unsuitable as a universal sample-size rule.

## Computation

For a sample of n families, enumerate the count of nonzero effects, then the number of wins among them. For each such sample, count all nⁿ ordered bootstrap draws mathematically. If k draws are nonzero, their sum is at most zero when at most half are wins. The lower quantile is positive exactly when the fraction of nonpositive bootstrap sums is strictly below 1/40. Replacing a loss by a win cannot decrease a fixed resample's sum. This permits a binary search for the first passing win count at each nonzero count. Weight the passing counts using the two binomial distributions.

The inner decision uses integer arithmetic. Outer probabilities use floating point. The calculation uses the full resampling distribution and a discrete inverse-CDF quantile. The existing estimator uses 10,000 seeded draws and interpolated sample percentiles. Finite draws and interpolation can change borderline decisions. The planner does not replace that estimator.

~~~sh
python -m scripts.family_design
uv run --offline --locked python -m pytest -q tests/test_family_design.py
~~~

The [scenario grid](family_design.json) stores probabilities from zero to one. Tests enumerate all resamples through five families, enumerate a complete four-family study distribution and check larger thresholds with independent integer convolution.

## Before collection

Specify one primary contrast and a practically meaningful change, pilot the distribution of family effects on separate development material, check sensitivity to heterogeneous magnitudes and measurement noise, and confirm feasibility with the actual estimator. Screen for semantic overlap and common templates before counting families. Repeating seeds, menu layouts or receipt types cannot increase this sample size. Until those conditions are met, keep the results descriptive.

The [seed sensitivity diagnostic](BOOTSTRAP_CHECK.md) compares this idealized calculation with the repository's 10,000-draw estimator on two deliberately borderline synthetic compositions.

Use the [local calibration report](CALIBRATION.md) to inspect ties, differing effect sizes and sensitivity to individual families before applying the grid to a new design.
