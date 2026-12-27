# AgentLab · Recovery under revised instructions

A Tuesday booking times out. Before the agent can check whether it exists, the customer asks to move it to Wednesday. Should the agent retry, move the appointment or create a new one?

This offline Python and SQLite benchmark records committed effects separately from tool responses. It checks whether a policy honors the latest request, preserves unrelated records and reports the outcome accurately.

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
- [Milestones](ROADMAP.md) · [Validation log](PROGRESS.md) · [Career evidence and interview prep](RESUME.md)

Use a milestone issue to define acceptance criteria. Work on a short-lived branch, attach reproduction steps and results to the pull request and record the reviewed revision before tagging a milestone. Keep source documents, local databases, private traces and credentials outside version control. Public release and license selection remain pending.

The GitHub Actions workflow supports manual runs. Pull request checks are opt-in via the repository variable `ENABLE_CI=true` after confirming the available Actions allowance. No hosted jobs are required for local verification.
