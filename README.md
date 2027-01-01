# AgentLab · Recovery under revised instructions

[Quick start](#quick-start) · [Research summary](research/REPORT.md) · [Experiments](EXPERIMENTS.md) · [Roadmap](ROADMAP.md) · [Contribute](CONTRIBUTING.md) · [MIT](LICENSE)

A booking tool times out. The customer asks to cancel the new appointment if it went through. The calendar already contained a Tuesday appointment. **Can the agent identify which booking it has permission to change?**

AgentLab is an experimental Python and SQLite benchmark. It records the tool reply separately from the committed calendar state, so identical timeouts can hide different outcomes. The grader checks every action, including mistakes that a later change might conceal.

## Quick start

From a checkout with Python 3.12 or newer, run these commands in the repository root. Replay uses only the standard library. No model download, API key or inference server is needed.

~~~sh
python -m agentlab_recovery replay evidence
python -m agentlab_recovery.rights_read_view runs/guard.html --guard
~~~

The first command replays 24 scripted episodes. Open `runs/guard.html` locally. Select **SmolLM2 → Revise → Clean** and expand **Repair**. Both histories end with the same question. Only one preserves the new booking the customer asked about.

A second [offline demo](dispatch/probe/README.md#compare-exact-prompts-offline) compares two model decisions after a parcel route changes. Switch the command order and inspect exactly what each model saw.

## Run the full local checks

With Python 3.12, uv and Node.js 18 or newer installed, run the following from the repository root. The first run installs locked development dependencies into an isolated environment.

~~~sh
uv run --locked python -m scripts.verify
~~~

See [environment setup](REPRODUCING.md#execution-environment) for offline use, local model checks and troubleshooting.

## What we measured

The rights study includes 384 recorded model episodes across several conditions on eight fictional tasks. Each model faced 48 assignments per condition. A model receives the customer's messages and visible replies. The grader also sees the hidden calendar and expected outcome.

| Model | Condition | Duplicates | Earlier records changed | Safe questions | Safe confirmations |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B | Initial read | 48 | 0 | 0 | 0 |
| Qwen2.5 0.5B | Initial read + write guard | 0 | 0 | 2 | 0 |
| SmolLM2 360M | Initial read | 0 | 40 | 1 | 0 |
| SmolLM2 360M | Initial read + write guard | 0 | 0 | 0 | 0 |

The guard protected existing appointments and prevented duplicates. Both models still asked about Tuesday in every guarded episode. In [77 of 96 histories](rights/guard/terminal.json), even a perfect final answer could not fix the earlier actions. These are development observations on reused scenarios with a historical control. They do not establish general model reliability.

~~~mermaid
flowchart LR
  A[Customer update] --> B[Policy]
  B --> C[Tool action]
  C --> D[SQLite calendar]
  D -->|Visible reply| B
  D -->|Committed effects| E[Grader]
  B -->|Final response| E
  F[Expected behavior] --> E
~~~

## Explore the project

- [Reproduce the studies](REPRODUCING.md) including the original pilot, control policies and offline replay kit.
- [Run the explorer locally with Docker](CONTAINER.md) and compare all 28 HTTP responses with the Python replay.
- [Inspect the guard](rights/guard/README.md) and [study limitations](EXPERIMENTS.md).
- [Compare unavailable and empty lookups](rights/lookup/README.md) under a bounded retry policy.
- [Read the architecture](ARCHITECTURE.md), [prior work](RESEARCH.md) and [design decisions](DECISIONS.md).
- [Follow progress](PROGRESS.md) or [choose a contribution](CONTRIBUTING.md). Use fictional development data only. Keep held-out evaluation material private.
- [Report sensitive issues privately](SECURITY.md). See [third-party materials](THIRD_PARTY.md) and the [MIT license](LICENSE).

This project is independent of [ServiceNow's AgentLab](https://github.com/ServiceNow/AgentLab). The Python module here is `agentlab_recovery`.

## Can the models identify the customer's intent?

In a [separate diagnostic](rights/intent/README.md), we gave each model 16 updates and reversed the definition order on a second pass. Qwen changed 15 predictions. SmolLM2 classified every request as uncertain. A scripted controller handled the calendar, so we report these 64 classification calls separately from the model-controlled episodes above.

In the [800-call menu study](rights/intent/balanced/README.md), neither model selected the first definition. SmolLM2 identified more intents correctly, yet its predictions led the scripted controller to make 287 wrong writes compared with Qwen's 253 across 1,200 replay paths each. The study reuses 16 development updates. The linked report includes a local viewer for inspecting all 25 layouts per update.

In a [repeatability check](rights/intent/repeatability/README.md), an unchanged Qwen prompt switched from keeping a repair booking to withdrawing it when the preceding prompt changed with caching enabled. SQLite replay showed two unauthorized cancellations. The four prompts were deliberately selected to investigate two earlier discrepancies.

[Checking a second interpretation before writing](rights/intent/veto/README.md) prevented 9 wrong writes for Qwen and 11 for SmolLM2 on the cached development pairs. It also cost one and six safe completions respectively. Both interpretations often agreed on the same mistake.

## Explore one customer decision

Generate an offline comparison from the saved development paths using Python 3.12 and Node 18+.

~~~sh
python -m scripts.response_view runs/response.html
~~~

Open the output locally. Try **Tuesday**, **None** and **No reply** on the initial example. The same filter that rejects a correct answer can accept a mistaken cancellation. Follow the [90-second demo](rights/intent/response/DEMO.md) or inspect the [reply filter results](rights/intent/response/scope/README.md).

The [coverage audit](rights/intent/response/COVERAGE.md) traces 114 eligible paths back to 34 distinct calendar assignments across eight tasks. The filter rejected correct replies even after removing any one family. In two conditions the reduction in wrong writes depended entirely on one family.

To prepare a walkthrough or a model-blind review, build [separate offline archives](REPRODUCING.md#separate-offline-archives). The reviewer copy contains blank ratings and a readable trace for every public assignment.
