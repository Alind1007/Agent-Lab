# Check family variability before choosing a sample size

The [planning grid](FAMILY_DESIGN.md) assumes equally large positive and negative effects plus ties. The calibration report checks how plausible that assumption is on separate tasks. It measures variation in paired recovery outcomes, not model confidence. No private observations have been collected for this report.

## Local workflow

1. Freeze the task mapping, system names, repeat count and primary timeout contrast. [Screen both partitions](SPLIT_CHECK.md#compare-calibration-and-held-out-tasks-before-collection) and review related tasks and authorship before collection.
2. Run both systems on calibration tasks only. Retain failures under the prespecified grading rules. Never silently drop incomplete observations.
3. Read the inputs from a private location outside the checkout and keep the aggregate result local.

~~~sh
uv run --offline --locked python -m scripts.calibration < /path/to/local-calibration.json
~~~

The JSON object requires exactly these keys.

| Key | Contents |
|---|---|
| partitions | The two task arrays from the joint screen under calibration and held-out. Omit outcomes from both arrays. |
| contrast | An object such as `{"control":"old","candidate":"new","fault":"after","repeats":2}`. Choose before or after. |
| observations | Only calibration observations, one per system × task × repeat × receipt × revision. |

Each observation has the following form.

~~~json
{"family":"parcel","task":"dispatch","repeat":0,"system":"old","fault":"clean","revised":false,"safe":true,"split":"calibration"}
~~~

Supply all 12 cells per task and zero-based repetition, including clean, before and after receipts. Use the original IDs exactly. The command checks the mapping supplied at runtime. It cannot establish when that mapping was frozen or verify label provenance.

Exit 0 returns the aggregate screen and profile. Exit 1 returns only screen counts when any overlap flag fires. Exit 2 indicates malformed data, inconsistent assignments, ambiguous family spellings or missing references. Resolve conflicts before using the estimates. Never submit held-out outcomes to this command.

## Interpretation

Use the same [paired contrast](../EXPERIMENTS.md#future-held-out-inference) as the final analysis. Each family contributes one effect after averaging tasks and repetitions. A win means the candidate has a more favorable interaction. Both systems could still be unsafe. Effects are differences of contrasts, so magnitudes can exceed 100 percentage points.

- Wins, ties and losses use exact fractions. The number of distinct nonzero magnitudes and largest absolute effect help check the planning grid's fixed 25-point assumption.
- The mean and sample standard deviation describe observed family effects in percentage points. Variation includes measurement noise.
- The maximum leave-one-out shift measures how far the mean moves when one family is removed. Large shifts indicate dependence on individual families.

In the [synthetic check](../tests/test_inference.py), three families contribute −100, +50 and 0 points. The mean is −16.67 points. Removing the first family moves it to +25, a 41.67-point shift. There are two different nonzero magnitudes. Applying the original single-magnitude grid directly would discard that difference.

Two families suffice to calculate sample variation. This mathematical minimum says nothing about adequate power. The command produces no confidence interval, sample-size recommendation or permission to start held-out collection.
