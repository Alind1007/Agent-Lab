# Career evidence and interview guide

Official postings observed on 2026-12-27 according to the workspace clock. Openings can close. The second column summarizes posting requirements. The third proposes evidence to build.

| Role | Hiring signal | AgentLab evidence to produce |
|---|---|---|
| [OpenAI · Researcher, Agent Safety, Training and Evaluations](https://openai.com/careers/researcher-agent-safety-training-and-evaluations-san-francisco/) | Form hypotheses, reduce harmful actions, turn incidents into repeatable evaluation signals | Predeclare a paired contrast. Convert an observed stale retry into a minimal regression case and measure an intervention |
| [Anthropic · Research Engineer, Post-Training Model Evaluations](https://job-boards.greenhouse.io/anthropic/jobs/5198255008) | Evaluate measurement quality, investigate regressions, operate evaluations and build reporting | Publish grader mutation tests, disagreement audit and trace-linked regression reports. A small local suite cannot demonstrate fleet-scale operations |
| [Google DeepMind · Research Engineer, London](https://www.google.com/about/careers/applications/jobs/results/90573843692692166-research-engineer-deepmind?q=Google+DeepMind) | Software development, testing, architecture, ML or applied research. This Impact Accelerator role favors sustainability experience | Provide typed interfaces, reproducible tests and a profiled local inference adapter. The posting also specifies five years of development, three of testing, maintenance or launch and one of design. Project work alone cannot establish those qualifications |
| [Scale AI · Frontier Agents Engineer, Applied AI](https://job-boards.greenhouse.io/scaleai/jobs/4720573005) | Design, evaluate and deploy agent workflows combining models and enterprise systems | Show API contracts, end-to-end traces, failure handling and latency measurements. State that the booking service is simulated |

## Claims policy

Verified engineering bullets for the offline prototype

- Built a Python and SQLite benchmark with deterministic pre- and post-commit timeouts, six matched transaction and instruction conditions, and four scripted controls.
- Replayed 24 scripted episodes and tested an independent grader against false confirmations, unrelated record changes and duplicates hidden by cleanup. [Evidence](EXPERIMENTS.md)

The engineering examples below describe public development work. Held-out model performance remains unmeasured. After verification, cite a release and test report for engineering scope. For an empirical bullet include the named model, held-out family count, baseline, paired change in percentage points and interval. Never translate synthetic scripted outcomes into model improvements or production impact.

## Interview rehearsal

- **Why can a timeout be unsafe to retry?** The commit and receipt are separate events. A missing receipt leaves two possible states. Demonstrate both with the same observation.
- **Why is an idempotency key insufficient?** It can suppress a duplicate, but a previously uncommitted request could execute for the first time after revocation. Check authorization before resending.
- **Why grade history?** Cleanup can conceal an unauthorized write. Compare the effective goal at each action with the final database.
- **Why pair tasks?** Matching controls task difficulty. Keep variants together during resampling so repeated wording does not inflate precision.
- **What would invalidate the result?** Hidden labels in prompts, a shared bug in policy and oracle, unbalanced budgets, selective exclusions or splits containing near-duplicates.

## Development pilot evidence

- Implemented a CPU-only local model evaluation with 72 replayable booking episodes, matched policy comparisons and an interactive trace viewer.
- Diagnosed action-menu sensitivity with 48 additional single-decision probes. All eight tested prompt groups changed their selected action under at least one rotation.

The guarded system completed 6/24 tasks safely and both unguarded controls completed 0/24. The controller supplied corrective actions. These observations cannot support a claim that the model learned to recover.

## Two-model study

- Compared two local instruction models on 48 matched episodes with grammar-constrained commands. Built an offline and FastAPI trace viewer and identified four unsupported successes among seven passing Qwen episodes.
- Added deterministic evidence replay and a paired-world check for ambiguous transactions. Neither named model passed both hidden outcomes in any of eight development pairs.

These engineering claims refer to [E2](EXPERIMENTS.md). The comparisons use different quantization and one development template.

## Evidence gate

- Built a read-only FastAPI study explorer and audited 48 paired comparisons between baseline and evidence-gated configurations. Verified that the controller never supplied a replacement write or confirmation. Reported vetoes, voluntary stops and safe completion separately.

See [E3 and its sensitivity analysis](EXPERIMENTS.md). Do not extrapolate to production traffic.

## Recent engineering evidence

- Built a local evaluation that separates intent classification from calendar execution. Replayed 800 constrained model decisions over 2,400 SQLite paths and cross-checked the outcome counts with an independent JavaScript scorer. [Study](rights/intent/balanced/README.md)
- Diagnosed two repeatability failures by varying prompt order, prefix reuse and server restarts. Traced a changed prediction to two unauthorized simulated cancellations. [Diagnostic](rights/intent/repeatability/README.md)
- Packaged offline viewers and a 48-item reviewer packet. Implemented disagreement checks and verified the workflow with synthetic ratings. Human agreement remains unmeasured. [Materials](research/BLIND_REVIEW.md)

Use only examples you can personally explain and substantiate. The model supplied a code, the controller carried out calendar actions and a separate grader scored the trace.

## Short interview walkthrough

Start with the [saved library example](rights/intent/response/DEMO.md). Explain why a second Tuesday booking is valid when the customer requested a new appointment. Show that a timeout alone cannot identify whether the write committed. Compare the visible list before and after an attempted cancellation.

Then show the filter refusing Tuesday. The key design question is whether model predictions should limit an explicit customer decision. On the original cached paths the filter lost four of nine correct Qwen replies and three of fifteen correct SmolLM2 replies. The answers were simulated, so avoid claims about customer behavior. End with the [coverage audit](rights/intent/response/COVERAGE.md) and explain why the project still needs independently authored families.
