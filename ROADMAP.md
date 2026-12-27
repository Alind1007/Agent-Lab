# Milestones and gates

The Word roadmap places this offline milestone in weeks 1–2. The next pilot uses four development cases × six variants × three model conditions (plain, prompted and programmatically guarded), for 72 assignments. Weeks 4–6 freeze matched analysis. Weeks 7–8 separate policy regressions from service delays. Timing remains provisional.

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
