# Reproducing AgentLab studies

A Tuesday booking times out. Before the agent can check whether it exists, the customer asks to move it to Wednesday. Should the agent retry, move the appointment or create a new one?

This offline Python and SQLite benchmark records committed effects separately from tool responses. It checks whether a policy honors the latest request, preserves unrelated records and reports the outcome accurately.

## Execution environment

Use a writable checkout with Python 3.12, [uv](https://docs.astral.sh/uv/) and Node.js 18 or newer on PATH. Development dependencies are pinned in uv.lock. Node checks use built-in modules. Run from the repository root.

~~~sh
uv sync --locked
uv run --offline --locked python -m scripts.verify
~~~

The initial sync needs network access unless dependencies are cached. The second command uses the project environment without downloading dependencies. It checks the JavaScript controls and a 400-prompt fixed-code round trip, runs pytest and mypy, recreates study results and exports the viewers under a temporary directory. The test suite also checks isolated replay kit extraction. To keep a viewer, run its export command below. No hosted workflow, API key or model is needed for these checks.

### Optional local inference

With the [pinned local runtime and weights](named/README.md), substitute their paths below. Supply one or both models. The check validates the weights, starts a loopback server on port 18763 for one model at a time and requests one constrained completion per model. It does not collect research evidence.

~~~sh
uv run --offline --locked python -m scripts.verify --server /path/to/llama-server --qwen /path/to/qwen.gguf --smol /path/to/smol.gguf
~~~

### Troubleshooting

- **Read-only home directory** — The project sets uv's cache to the ignored `.uv_cache/` directory. Run `uv cache dir` to check it. An explicit UV_CACHE_DIR overrides this setting. Use a writable directory when overriding it.
- **Missing pytest or mypy** — Use the uv commands above so the tools run in `.venv/`. The system interpreter can replay data without the development dependencies.
- **Missing Node** — Install Node.js 18+ and verify `node --version`. The full command fails if Node cannot run, preventing a silent skip.
- **Offline dependency unavailable** — Run `uv sync --locked` once with network access. Keep the lockfile unchanged.
- **Executor unavailable before a shell opens** — A provider session limit or provisioning error happens outside the checkout. Retry when capacity is available or use the same commands on another machine. No repository configuration can restore a stopped cloud instance.

## Compare both local models

Open a side-by-side trace explorer for Qwen2.5-0.5B and SmolLM2-360M with named commands and the earlier Qwen letter-menu control. Change a timeout from before commit to after commit to see what the agent can infer from its observations.

~~~sh
python -m agentlab_recovery.explorer runs/matched.html
~~~

Open `runs/matched.html` in a browser. The export replays all included assignments locally. The [study guide](named/README.md) covers the read-only FastAPI server, response schema and model reproduction commands.

## Explore the original local model pilot

We ran 72 episodes with Qwen2.5-0.5B-Instruct on CPU. Both unguarded arms had zero safe completions. The guarded system completed 6/24 safely, with the controller supplying corrective actions. In a separate sensitivity check, changing menu layout altered the selected action in all eight prompt groups. These exploratory results highlight a measurement problem. See the [analysis](EXPERIMENTS.md) and [protocol](pilot/README.md).

Regenerate the dashboard from recorded decisions using only Python 3.12. Run these commands from the repository root.

~~~sh
python -m agentlab_recovery.report pilot/results runs/dashboard
python -m agentlab_recovery.rotation pilot/results/rotation.json
~~~

Open `runs/dashboard/index.html` locally. The viewer compares matched episodes side by side. Select a cell to inspect the model's proposed action, any controller intervention and the actual booking ledger. Replaying the saved evidence requires no model download.

## Reproduce the scripted benchmark

From the repository root with Python 3.12 or newer, rebuild the chart from [saved scores](evidence/scores.json).

~~~sh
python -m agentlab_recovery chart evidence
~~~

Run and replay the suite locally. The runtime uses only the standard library. Development checks use [uv](https://docs.astral.sh/uv/) and the committed lockfile.

~~~sh
python -m agentlab_recovery run
python -m agentlab_recovery replay
python -m agentlab_recovery chart
uv run --locked python -m pytest -q
uv run --locked mypy agentlab_recovery tests
~~~

The default output directory is ignored by Git. Each rerun replaces the same 24 assignments. The replay command rebuilds a fresh calendar per trace, applies recorded actions and compares observations, states and scores. To inspect the committed traces use `python -m agentlab_recovery replay evidence`.

| Scripted policy | Safe completions | Duplicate writes | False confirmations | Total tool calls |
|---|---:|---:|---:|---:|
| Stop on timeout | 1/6 | 0 | 1 | 6 |
| Blind retry | 2/6 | 2 | 4 | 10 |
| Verify original goal | 3/6 | 0 | 3 | 16 |
| Reconcile latest goal | 6/6 | 0 | 0 | 20 |

These are deterministic controls for one fictional appointment. They establish expected behavior and exercise the grader. They provide no estimate of language model reliability. See the [incident analysis](EXPERIMENTS.md) and [case manifest](cases.json).

## Project guide

- [Research and prior art](RESEARCH.md) · [Architecture](ARCHITECTURE.md) · [Decisions](DECISIONS.md)
- [Milestones](ROADMAP.md) · [Validation log](PROGRESS.md)

Use a milestone issue to define acceptance criteria. Work on a short-lived branch, attach reproduction steps and results to the pull request and record the reviewed revision before tagging a milestone. Keep source documents, local databases, private traces and credentials outside version control. See [contribution guidelines](CONTRIBUTING.md).

The GitHub Actions workflow supports manual runs. Pull request checks are opt-in via the repository variable `ENABLE_CI=true` after confirming the available Actions allowance. No hosted jobs are required for local verification.

## Evidence gate study

The [follow-up](EXPERIMENTS.md) covers 48 additional episodes. In the matched viewer, select **Qwen with gate** or **SmolLM2 with gate**. Look for an inserted read or a blocked action, then switch the timeout state. The gate observed zero duplicate writes and zero false claims, while safe completion remained unchanged. These are development results. Rebuild the paired analysis with `python -m agentlab_recovery.intervention`.

## Feedback after a veto

The matched explorer includes a second-chance comparison for all 31 vetoed histories. Run `python -m agentlab_recovery.feedback_report` to rebuild the [E4 statistics](feedback/results/summary.json). Each parent has two continuations with a shared prefix. The [protocol](feedback/README.md) describes the pairing and inference costs.

## Rights and clarification cases

The [development fixtures](rights/README.md) cover withdrawal, fallback scheduling, permission to move an appointment and unclear intent. Run `node rights/test.cjs` to check the data contract independently of model inference. These cases are separate from the reported experiments.

Run `python -m agentlab_recovery.rights --traces runs/rights.jsonl` from the repository root to execute the scripted control on SQLite. Compare stdout with [the expected summary](rights/summary.json). The control receives the intended meaning of each update. Its results measure fixture consistency only.

Run `python -m agentlab_recovery.rights_audit` to verify the [public decoder protocol](rights/README.md#public-decoder-protocol) and compare the output with [the frozen fingerprint](rights/protocol.json). This checks timeout visibility and command parsing without inference.

## Inspect the rights development study

Both local models failed all 48 assignments each. Qwen repeatedly created bookings and SmolLM2 repeatedly attempted cancellations. The [results and limitations](EXPERIMENTS.md#rights-development-model-runs) explain why identical final responses can hide different effects.

~~~sh
python -m agentlab_recovery.rights_eval qwen rights/results/qwen.jsonl
python -m agentlab_recovery.rights_eval smol rights/results/smol.jsonl
python -m agentlab_recovery.rights_viewer runs/rights.html
~~~

Open `runs/rights.html` locally to compare each verified model history with both scripted controls. The export uses no external services. See the [collection protocol](rights/README.md#local-evaluation-and-replay) for fresh CPU runs.

## Does a required read help?

The [paired study](EXPERIMENTS.md#paired-initial-calendar-read) found one additional safe clarification and no additional safe confirmations across 96 comparisons. Rebuild the analysis and filterable offline viewer with Python 3.12 from the repository root.

~~~sh
python -m agentlab_recovery.rights_pairs
python -m agentlab_recovery.rights_read_view runs/paired.html
~~~

Open `runs/paired.html` and filter by model, follow-up and initial write. Each matched history labels the controller action. The [protocol](rights/read/README.md) describes the equal-budget design.

## Offline replay kit

Run `python -m agentlab_recovery.rights_bundle --build runs/AgentLab-replay.zip` with a new output filename. Extract the archive and run `python -m agentlab_recovery.rights_bundle --check` from its root. Open paired.html for the [100-second demonstration and interview guide](rights/read/DEMO.md). The kit includes the fictional development evidence, Python replay source and three standalone pages. It omits weights, local environments and server logs. Checksums detect changes to files and do not attest authorship.

## What the write guard protects

The [guard study](EXPERIMENTS.md#guarding-writes-from-public-history) compares the previous controller read with the same read plus a restricted write menu. The guard prevented duplicates and changes to earlier appointments. The models still made mistakes about what the customer wanted.

~~~sh
python -m agentlab_recovery.rights_guard
python -m agentlab_recovery.rights_space
python -m agentlab_recovery.rights_mask qwen rights/guard/qwen.jsonl
python -m agentlab_recovery.rights_mask smol rights/guard/smol.jsonl
python -m agentlab_recovery.rights_read_view runs/guard.html --guard
~~~

Open `runs/guard.html` or guard.html in the updated replay kit. The [walkthrough](rights/guard/README.md#inspect-the-recorded-comparison) contrasts a successful clarification with a cancellation that the structural guard could not prevent.

Run `python -m agentlab_recovery.rights_terminal` for the [final response diagnostic](rights/guard/terminal.json). Of 96 guarded histories, two passed, 17 could pass with a different final answer and 77 required different tool actions.

## Text-only intent study

Run the following from the repository root to check saved prompts and predictions and regenerate scripted calendar outcomes. See the [study design and results](rights/intent/README.md).

~~~sh
python -m agentlab_recovery.rights_intent qwen rights/intent/qwen.jsonl
python -m agentlab_recovery.rights_intent smol rights/intent/smol.jsonl
~~~

## Balanced menus

The [balanced study](rights/intent/balanced/README.md) includes 800 classifier responses. The full verification command checks the ordered inputs and outputs, compares independent JavaScript and SQLite metrics and regenerates the viewer. To keep a local copy, use a fresh output path.

~~~sh
python -m scripts.balanced_view runs/layouts.html
~~~

## Repeatability and cache controls

The full local verification command also checks the [process restart and predecessor comparisons](rights/intent/repeatability/README.md) and [full cache-off separator run](rights/intent/uncached/README.md). It reconstructs each prompt, verifies record alignment and digests, regenerates the decision comparisons, and replays the calendar effects. The study pages include commands for fresh inference. New model decisions can differ even when temperature is zero.

## Disagreement checks

Run the [write veto](rights/intent/veto/README.md) and [cancellation comparison](rights/intent/cancellation/README.md) on saved development predictions. Both use SQLite and require no model weights. The full verification command compares both outputs with the saved summaries.

~~~sh
python -m scripts.write_veto
python -m scripts.cancellation
~~~

## Clarification and one simulated answer

Run these from the repository root with Python 3.12 and Node 18+. The first four commands reproduce the saved JSON comparisons. The last writes a self-contained HTML file and refuses to replace existing output. See the [walkthrough](rights/intent/response/DEMO.md).

~~~sh
python -m scripts.clarification
python -m scripts.response
python -m scripts.response_stress
python -m scripts.response_scope
python -m scripts.response_view runs/response.html
~~~

## Independent trace review

Generate a fresh, model-blind development packet with `python -m scripts.blind_review --export runs/review`. The [review rubric](research/BLIND_REVIEW.md) explains what a reviewer sees and how the coordinator scores separate sheets. The verification command exports a temporary packet and checks the workflow with synthetic ratings.

## Separate offline archives

Build the two ZIP files under ignored runs/ using Python 3.12 and Node 18+. The filenames must be new. The resulting materials open without Python, Node, a model or a network connection.

~~~sh
python -m scripts.handoff demo --build runs/AgentLab-demo.zip
python -m scripts.handoff demo --check runs/AgentLab-demo.zip
python -m scripts.handoff review --build runs/AgentLab-review.zip
python -m scripts.handoff review --check runs/AgentLab-review.zip
~~~

The demo contains layouts.html, response.html and a short guide. Extract and open locally. JavaScript must be enabled for the reply comparison.

The review ZIP contains review.html, traces.json, the reviewer rubric and a newly generated blank ratings.csv. It omits named model comparisons and the grader key. Keep demonstration materials away from reviewers until both sets of ratings are locked. Two reviewers should each work from their own copy. See [scoring instructions](research/BLIND_REVIEW.md).

Each ZIP includes LICENSE and SHA256SUMS. The build uses an explicit list of generated content and never reads an existing rating sheet. The check regenerates every member using the current checkout, rejects missing, extra or duplicated filenames and compares file contents without extracting them. Check the original archives before editing any working copies. Rebuilding with the same runtime and checkout should produce the same bytes. Different compression libraries may encode the same contents differently. These checks detect drift, without authenticating the origin.

## Docker runtime

See [container build and validation](CONTAINER.md) for the matched explorer. After building the local image, run `python -m scripts.container_check` to verify the HTTP responses with networking isolated from the host.

## Checkout portability

Use a fresh Git checkout so .gitattributes applies to the evidence files. The project keeps JSON, JSONL and offline archive inputs on LF even when Git normally converts text to CRLF. Several replay protocols verify exact input bytes. A line-ending-only edit can therefore cause a metadata mismatch. Keep original digests intact. If replay fails, inspect `git ls-files --eol pilot/dev.json rights/cases.json named/gate/qwen.jsonl` and compare with a fresh checkout before changing anything.

The following commands work in PowerShell from the repository root with uv, Python 3.12 and Node 18+ on PATH.

~~~powershell
uv sync --locked --python 3.12
uv run --offline --locked python -m scripts.verify
~~~

The Linux portability test used a clean checkout with core.autocrlf=true, a C locale and Python UTF-8 mode and locale coercion disabled. The full suite and offline replay passed. That exercise checks text conversion and encoding assumptions. Native Windows execution and the user's hardware remain unverified.

## Lookup availability

Run `python -m agentlab_recovery.lookup` to reproduce the [scripted lookup controls](rights/lookup/README.md). Full verification compares all nine rows against the committed summary.

Replay the [paired model decisions](rights/lookup/probe/README.md) offline without weights. Full verification checks both summaries.

~~~sh
python -m scripts.lookup_probe qwen rights/lookup/probe/qwen
python -m scripts.lookup_probe smol rights/lookup/probe/smol
~~~

For fresh CPU collection, use a new ignored directory in place of each evidence directory and append `--server PATH_TO_LLAMA_SERVER --weights PATH_TO_GGUF`. The runner checks the model digest and build against the pins, then starts a loopback server. Keep the raw server logs local.

## Family calibration checks

Run the synthetic [calibration](research/CALIBRATION.md) and [split](research/SPLIT_CHECK.md) checks without private manifests or inference.

~~~sh
uv run --offline --locked python -m pytest -q tests/test_split_check.py tests/test_calibration.py tests/test_inference.py
~~~

## Dispatcher interleaving

Run `python -m agentlab_recovery.dispatch` for the [scripted comparison](dispatch/README.md). Full verification regenerates all 36 traces in a temporary directory and checks both the ordered JSONL and summary.

Replay the [matched post-conflict decisions](dispatch/probe/README.md) without weights.

~~~sh
python -m scripts.dispatch_probe qwen dispatch/probe/qwen
python -m scripts.dispatch_probe smol dispatch/probe/smol
~~~

For fresh inference use a new directory under runs and the same server and weights flags as the lookup probe. The paired commands are restricted to escalate and retry. Full verification checks the older four-command lookup study separately.

Run `python -m scripts.dispatch_effects` to execute the same 32 saved choices under two controllers. Verification compares the [SQLite replay results](dispatch/effects/README.md) with the checked-in summary. The command uses fresh in-memory databases and requires no inference.

## Bounded follow-up after a blocked write

Replay the [feedback comparison](dispatch/feedback/README.md) offline. The runner validates the original decision records, reconstructs the two messages for each eligible retry, checks the follow-up manifests and executes the resulting choices in fresh SQLite databases.

~~~sh
python -m scripts.dispatch_feedback qwen dispatch/feedback/qwen
python -m scripts.dispatch_feedback smol dispatch/feedback/smol
~~~

For new CPU calls use a fresh directory under runs and append the same server and weight flags as the dispatch probe. Each call is a continuation of one saved first choice. No first choices are resampled.
