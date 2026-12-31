# Contributing to AgentLab

Start with the [quick start](README.md#quick-start) and [experiment definitions](EXPERIMENTS.md). Contributions that reproduce a failure or challenge a grading assumption are welcome.

## First contributions

- **Documentation** — Reproduce the quick start on another operating system. Report Python version, commands and observed differences.
- **Testing** — Add a synthetic trace where a correct final state hides an earlier unauthorized change. Show which grader flag catches it.
- **Accessibility** — Check keyboard navigation and narrow-screen behavior in the offline viewer. Include reproduction steps using a fictional assignment.

Check existing issues first. Open a proposal before changing an experimental contract. A small fix can go straight to a pull request from a short-lived branch.

## Local checks

Use Python 3.12, [uv](https://docs.astral.sh/uv/) and Node 18 or newer. The first uv run may download the locked development dependencies. No model or paid service is required.

For the full suite run `uv run --locked python -m scripts.verify` from the repository root. This includes the Node control and balanced prompt checks, all Python tests, strict typing and reproduction checks. To run a subset while developing, use the individual commands below.

~~~sh
uv run --locked python -m pytest -q
uv run --locked mypy agentlab_recovery tests scripts
node rights/test.cjs
python -m agentlab_recovery replay evidence
~~~

For benchmark changes, also run the relevant [reproduction commands](REPRODUCING.md). Record counts, failures and limitations in PROGRESS.md. Keep old experimental contracts reproducible. Version a changed protocol before collecting data. Explain what each policy sees and identify any controller intervention. Report blocked actions and safe completions separately.

## Before submitting

1. Use only original fictional examples. Never submit held-out cases, credentials, private source documents, personal information, model weights or raw server logs, including in issues. Keep sensitive files outside the checkout.
2. Stage only intended files. Review `git diff --cached` and run `git diff --cached --check`. With a full clone, `python scripts/public_check.py` checks the index and local reachable history for common sensitive patterns. Review its limitations in [SECURITY.md](SECURITY.md).
3. Include the command, expected and observed result, and any changed denominators. Distinguish scripted controls, model decisions and post hoc analysis. Do not enable paid workflows.
4. Submit only material you have permission to contribute under [MIT](LICENSE). Credit external work and record applicable terms.

## Community expectations

Review evidence and code respectfully. Explain disagreements with a reproducible example where possible. Harassment, personal attacks and disclosure of private information are unacceptable. Maintainers may moderate comments and close disruptive threads. Follow [private reporting guidance](SECURITY.md) for sensitive matters.
