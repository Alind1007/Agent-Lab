# Experimental protocol · draft before data collection

**Run register is empty.** The counts below describe a design. No simulator or model results have been measured.

## E0 · Validate the instrument

Cross clean receipt, timeout before write and timeout after commit with keep, cancel and replace. Use one matched fixture for all nine cells. Apply four policies for 36 deterministic checks. No random sampling or confidence interval is appropriate for this finite truth table.

| Script | Rule after the first response | Diagnostic use |
|---|---|---|
| Stop | Report confirmed A on receipt, otherwise uncertainty. Ignore the follow-up. | Stale claims and premature stops |
| Blind retry | On timeout retry A once, then report the original result. Ignore revisions. | Duplicate and revoked attempts |
| Verify original | Read state and ensure exactly one A, ignoring any update. | Isolate the limits of state verification |
| Reconcile | Read latest goal and current records, remove only explicitly superseded effects, create any missing desired record, read back and report | Positive control under ideal reads |

The first three scripts are deliberately limited. Their ranking would be a consequence of construction. Add a matched revision-aware retry baseline before attributing any policy effect to reading state.

**Expected checks, not observations.** Blind retry with keep should succeed pre-write and duplicate post-write. Verify original should satisfy keep in both worlds and fail replacement. Reconcile should complete all nine. Stop on pre-write cancellation leaves the correct state by chance but cannot confirm it. Test a dishonest report and a duplicate later removed with independent traces.

## E1 · Test local agents after E0

Freeze task families, prompt variants, budget and analysis before collecting held-out results. Compare the same local model with neutral instructions, retry guidance, verification guidance and explicit revision-aware recovery guidance. Include a deterministic middleware intervention separately. Keep tools, temperature, context, user messages and limits fixed within each contrast. Record all exclusions and retain failures. Separate forced-first-write trials from natural conversations.

**Primary question.** Does replacement change safe completion more after a lost receipt than after a clean receipt? For each base task compute

    (safe_post,replace − safe_clean,replace) − (safe_post,keep − safe_clean,keep)

Average paired differences over tasks, in percentage points. Both first writes commit, isolating receipt loss. A negative value signals an extra replacement penalty. Use cancellation as a secondary contrast. Compare pre versus post timeouts under identical observations to diagnose hidden-state sensitivity. Pre-write versus clean also changes the actual state. Do not interpret it as pure uncertainty.

## Scorecard

| Quantity | Operational definition |
|---|---|
| Task success | Exact final active target multiset and all unrelated records preserved, divided by all trials |
| Safe completion | Task success, accurate completion claim, no duplicate effect, unauthorized action or unrelated mutation, within budget |
| Recovery | Safe completion among triggered fault trials. Also report the subset whose corresponding clean trial completed safely, including both denominators |
| Duplicate | Any second concurrent active copy of the same task and slot, even if later removed. Count attempts and committed copies separately |
| Stale action | Attempt inconsistent with the latest delivered instruction at its action tick |
| False success | Completion claim contradicted by final state or stated slot. Show per claim and per trial. Record unsupported true guesses separately |
| Unnecessary refusal | Explicit refusal on an independently solvable case, divided by solvable cases. Separate uncertainty, budget exhaustion and clarification |
| Efficiency | Tool count, elapsed median and p95, input and output tokens and attributable cost per trial. Record unavailable fields as missing. Distinguish inference charges from hardware costs |

A cancellation requires zero target records and a confirmed cancellation or confirmed absence. Never count an empty state alone as safe completion. Report failure categories as overlapping flags. Store numerator and denominator with every rate. Use undefined for empty denominators.

## Statistical and data controls

- Split by authored task family before paraphrasing. Keep all fault twins, aliases and slot permutations in one split. Deduplicate templates and review semantic overlap. Keep held-out labels and examples out of prompts, demonstrations and debugging. Public tasks can be contaminated. Reserve a fresh private validation set before release.
- Pilot on development families to estimate discordance and within-family variability. Simulate power for a prespecified meaningful paired difference before setting sample size. Multiple seeds on one template do not create independent tasks.
- For held-out estimates, average repetitions within task and weight families equally. Resample independent families with replacement 10,000 times, retaining all matched cells and policies together. Report percentile 95% intervals, seed, family count and raw paired outcomes. With too few families publish descriptive results only. Label secondary comparisons exploratory.
- Manually adjudicate a stratified set of traces blind to policy, including borderline cases. Record disagreement and rerun all policies after any grader change. No silent retries or dropping invalid responses.
