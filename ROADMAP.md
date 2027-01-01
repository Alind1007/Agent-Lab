# Milestones and gates

The team advances on validation, without calendar waits. The development pilot uses four development cases × six variants × three model conditions (plain, prompted and programmatically guarded), for 72 assignments. Freeze a held-out design only after studying pilot failure modes. Compare behavior and timing separately.

| Stage | Deliverable | Evidence required to advance |
|---|---|---|
| 0 · Requirements | Review Word document, inventory target machine, resolve naming, record source-to-design changes | Source review or explicit waiver and documented target constraints |
| 1A · Simulator | Typed Python package, SQLite fixtures and deterministic fault schedule | Pytest proves different persisted states, identical timeout observations, isolation and repeatability |
| 1B · Measurement | Four reference scripts, independent grader, six variants, CLI, trace export and CI | All 24 expected outcomes reviewed individually, negative tests below, two identical logical replays, clean installation |
| 2 · Dataset | Vary ownership, slot availability and user wording. Add opaque lookup and ambiguous cancellation permission as distinct strata | Versioned manifests, family separation audit, manual grading agreement and fixed analysis plan |
| 3 · Local inference | One local adapter, prompt ablations, then second model through the same interface | Record weights, license, sampling and resource use. Pilot before freezing held-out runs |
| 4 · Analysis | Paired estimates, failure taxonomy, reproducible plots, technical report | Rebuild tables from raw traces. Document null findings, exclusions and limitations |
| 5 · Presentation | Read-only FastAPI, frontend, container and demo | Filter by fault and revision, compare matched timelines, expose denominators, validate against CLI. Obtain approval before publication |

## Milestone one review checklist

- Current modules under agentlab_recovery are service, policies, runner, grading and the command-line entry point. Keep fixtures, hand-written expected outcomes and integration tests outside the runtime package.
- Check a raw database snapshot after each fault. Verify clean and post-write both commit exactly once. A second create must not inherit the first fault. A new episode must reset the schedule.
- Assert the two timeout histories match until the first state-revealing call. Reject any public field revealing the fault. Verify the update is delivered exactly once before recovery.
- Inject a wrong slot, a stale retry, an unrelated cancellation, a repaired duplicate, an unsupported success and a budget overrun. Verify each flag independently. Mutate the grader deliberately to demonstrate the tests detect a missed duplicate.
- Exercise the CLI end to end on a fresh database. Require static typing, pinned development dependencies, pytest and CI across Linux and Windows before claiming portability.

## Demonstration plan · 100 seconds

Start with two identical timeout transcripts (0–15 s). Reveal the two database states and the revised instruction (15–35 s). Replay blind retry and reconciliation side by side (35–65 s). Show a correct final state with an unsafe history (65–80 s). End with the reproducible command, sample size and limits (80–100 s). Label scripted demonstrations clearly.

## Next validation gates

- Counterbalance the letter-to-action mapping and change the decoder format independently. Keep the current development fixtures for debugging.
- Add distinct task families and hold them apart before paraphrasing. Expand permission and visibility conditions only after writing new grading expectations.
- Compare a second local model with the first using the same audited interface. Evaluate a controller that parses raw intent separately from the current structured-goal controller.
- Freeze the held-out study only after defining the independent unit, power calculation and adjudication sample. Keep the current four correlated contexts out of confirmatory claims.

## Named-action milestone

Two named-action adapters share the same grammar and CPU transport. The matched explorer supports offline export and FastAPI. Tool description ordering still affects choices. Prioritize evidence checks, counterbalancing and independent task families before drawing population-level conclusions.

## Evidence gate milestone

The conservative gate prevented observed duplicate effects and false claims in the development set. Completion did not increase. The next controlled study should compare immediate veto with bounded corrective feedback while keeping the structured-goal privilege, model and tool budget fixed. Measure utility and dangerous actions separately.

## After the feedback study

E4 observed only one safe rescue, on an unchanged request. The next priority is an independent, versioned scenario design. Specify rights, task identity, ambiguous user updates and allowed clarification outcomes. Validate with hand-written counterexamples before further model collection. Keep development and held-out families separate and plan a no-feedback repetition control to estimate decoding variability.

The rights development contract now runs on SQLite. Before collecting more model outputs, freeze the public action and response format, test prompt isolation on timeout twins and compare simple policies without intent labels. Keep clarification quality separate from task completion.

The two update-blind controls are recorded in [the rights comparison](rights/README.md#controls-without-intent-labels). Next, specify a public prompt and parser and verify exactly what each policy can see before model collection.

The public rights-chat-v1 protocol is frozen for development. Next, build a replayable local collection runner with explicit inference failure accounting. Validate recorded decisions against regenerated prompts and command sets before comparing model runs with the update-blind controls.

Both local models exhausted the recovery budget without listing in the rights development run. Next, predefine a paired diagnostic comparing a controller-supplied initial list against an unchanged repeat. Count that list against the same budget and track subsequent writes, verification, safe confirmations and safe questions separately. Attribute the forced read to the controller. Preserve the existing unassisted results.

The paired study and offline replay kit are complete. An initial read alone yielded no safe confirmations. Next, define a policy that can reject changes to earlier IDs using public history alone. Track blocked attempts separately from successful recovery, keep the same tool and decoding budgets, and test on scripted counterexamples before any further model collection.

The write guard prevented earlier-record changes and duplicates. Both models used the same terminal response in every constrained run. Next, separate reporting accuracy from tool selection by scoring fixed terminal policies on verified histories. Use a balanced scripted control and distinguish descriptive post hoc rescoring from new model outputs before designing an intent intervention.

The post hoc reporting diagnostic identified 77 of 96 constrained histories that could not pass with any final answer. Next, test intent-sensitive action selection using visible text, retain the structural guard, and measure additional harm from misreading permission alongside safe outcomes. Keep all current fixtures in development.

The first text-only classification comparison is complete. Next, counterbalance definition position and label names separately on the same development updates. Include constant-label and shuffled-text controls. Measure wrong writes and unnecessary questions alongside exact label accuracy. Reserve independent, privately authored families for a later evaluation.

The 800-call balanced study and matched agreement analysis are complete. The two models never selected the first definition. Next, isolate the boundary between the instructions and the first menu entry using a fixed separator intervention. Predefine paired outcomes and check all prompts before fresh collection. Keep this diagnostic on development cases and preserve the original menu protocol.

The separator experiment is complete. SmolLM2 selected first only when the letter was A. Qwen also changed two answers on identical prompts across runs. Before interpreting more formatting comparisons, measure repeatability under controlled prompt ordering and cache settings. Keep whole-run and within-run differences separate.

The targeted repeatability check reproduced both earlier Qwen changes. Next, quantify how much the original separator result depends on prefix reuse by repeating the original paired schedule with caching disabled, including all 80 pairs per model. Keep the original evidence and distinguish this sensitivity check from independent validation.

The full cache-off comparison is complete. Next, test a public-history veto on destructive actions when two independently rendered versions of an instruction yield conflicting plans. Define the cost of abstention, include stable but wrong controls and preserve the original single-call evidence. Separate post hoc scoring from new inference and keep development distinct from independent evaluation.

The write veto is complete. Most remaining wrong writes involved identical labels. Next, evaluate whether a second check for cancellations can recover more of the missed errors. Compare against suppressing every cancellation and account for valid withdrawals blocked, requests left unresolved and any added calls.

The cancellation comparison covers all four alternative rotations of each menu factor. Next, design a prospective test of clarification after disagreement. Score requests for confirmation separately from required questions and successful completion. Preserve the stop-only baseline and count the cost of involving a customer.

The [terminal clarification comparison](rights/intent/clarification/README.md) is complete. Next, follow the [one-answer protocol](rights/intent/response/PROTOCOL.md) to measure assisted recovery under silence, deferral and an ideal structured answer. Keep the user burden and additional tool calls visible.

The [assisted simulation](rights/intent/response/README.md) improved confirmations only with ideal responses. Next, follow the [incorrect answer protocol](rights/intent/response/stress/PROTOCOL.md) and check how often a valid but mistaken choice could lead to a wrong change.

The mistaken-selection analysis is complete. Next, assess the [proposed-outcome filter](rights/intent/response/scope/PROTOCOL.md) against both ideal and mistaken replies.

The proposed-state restriction can reject valid replies. Next, make the trade-off inspectable by tracing individual decisions from the public list through the simulated answer to the SQLite outcome. Include both retained and refused correct answers.

The one-answer walkthrough is complete. Next, audit how many distinct updates and task families contribute to each assisted comparison. Report both path counts and coverage. Check whether conclusions are concentrated in one family before planning further collection.

The [coverage audit](rights/intent/response/COVERAGE.md) shows why counting correlated paths as independent evidence is unsafe. Next, plan the family-level sample size for future paired evaluation under explicit assumptions about ties and effect size. Keep planning examples separate from observed development results.

The [family planning grid](research/FAMILY_DESIGN.md) covers ties and equal-magnitude effects. Next, compare its exact discrete endpoint with the seeded 10,000-draw implementation on synthetic boundary cases. Keep collection gated on evidence about realistic family variability.

The synthetic boundary check is complete. Next, provide an offline screen for family, task and template overlap before a future private evaluation. Exercise it with public and synthetic inputs only. Preserve the requirement for semantic review.

The offline overlap screen is ready for local review. Before collecting new evaluation evidence, separate structural checks from human judgments about independence. Next, define a reproducible blinded review workflow using public example traces to test it.

The model-blind development packet and two-sheet comparison are implemented. Human ratings remain outstanding. Next, make the review and interactive demonstrations reproducible from an offline public-only handoff without including any filled ratings or development environment.

The offline handoffs are complete. Independent human review and fresh evaluation families remain outstanding. Keep published project summaries aligned with the development evidence and distinguish the model, controller, grader and simulated user.

The [read-only explorer image](CONTAINER.md) passed local Docker checks. A Git checkout with automatic CRLF conversion failed the matched-study metadata check. Fix the evidence line endings and rerun a clean checkout before assessing native Windows support.

The automatic line-ending and non-UTF-8 locale regression checks passed in a fresh Linux checkout. Native Windows runtime verification still requires a Windows environment. Keep platform claims scoped to observed results.

The lookup-dev1 development stratum now distinguishes unavailable reads from an unresolved customer decision. The new public wording must also be included in overlap screening before evaluating any future private split.

The lookup wording is now screened and the [paired decision study](rights/lookup/probe/README.md) is complete. Keep both successful and unavailable reads in future comparisons. Retry frequency on outages alone obscures unnecessary retries. Fresh independent families, human grading agreement and calibration on a separate split remain open before held-out evaluation.

The [joint overlap screen](research/SPLIT_CHECK.md) and [calibration report](research/CALIBRATION.md) passed synthetic checks. Actual calibration still requires reviewed independent tasks and separate outcomes. Use observed variability to reassess the sample-size assumptions before freezing the held-out design.

The dispatch extension now covers an intervening hold, a harmless edit as a paired decision prompt, and an offline comparison. It is a single public development task. Its model choices have no executed effects. Future closed-loop tests should measure harmless writes and protected holds under the same simulator and keep order variants paired.

The [recorded-choice replay](dispatch/effects/README.md) now executes both kinds of edit under identical SQLite conditions. This leaves open the behavior of a model that can make another decision after the controller intervenes. The replay supplies no independent calibration data.
