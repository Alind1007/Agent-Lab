# Engineering decisions

| Choice | Why | Revisit when |
|---|---|---|
| Keep AgentLab as a working title | [ServiceNow AgentLab](https://github.com/ServiceNow/AgentLab) already uses the [agentlab distribution](https://pypi.org/project/agentlab/) for BrowserGym research. Use agentlab_recovery internally to reduce confusion | Check distribution and repository names before release |
| Logical fault schedule | Wall-clock sleeps create flaky tests and can reveal the condition | Evaluate network timing in a separate study |
| SQLite per episode | Transactions and direct inspection make commit boundaries testable at low cost | Measure contention before introducing PostgreSQL |
| Deterministic oracle | Explicit goals and reversible actions permit exact labels | Add blinded human grading for ambiguous natural language |
| Delay idempotency keys | Automatic deduplication hides the failure mode under study | Add as a crossed intervention, binding keys to immutable payloads and logical operations |
| Local CPU first | The reference suite requires no GPU or external inference | Choose quantization and context after target inventory and memory measurements |
| Delay dashboard and Docker | The trace schema and reference outcomes should stabilize first | Package after clean command-line reproduction |
| MIT for original code and documentation | Preserve attribution and permit reuse. See [third-party terms](THIRD_PARTY.md) | Review any new external materials before distribution |

## Source reconciliation

Use the Word plan’s six primary cells and atomic move. Cancel-and-rebook introduces an avoidable intermediate state. Keep all four scripted diagnostics from the brief and separate them from the three later model conditions. The v1 ledger uses ordered full snapshots for auditability on a tiny fixture. Move to a durable event journal when crash recovery becomes an experimental variable.

## Local model pilot

Use a small Apache-2.0 Qwen model in a CPU-only llama.cpp process. A single constrained letter keeps inference inexpensive and removes JSON syntax as a confound. It also introduces a possible menu-position effect. A separate cyclic rotation probe tests this risk. Before generalizing, compare with a counterbalanced menu and independently validated structured calls.

Keep inference and visualization separate. A self-contained report works without an inference server, live database or credentials. Defer the FastAPI service until multi-run browsing or live experiment management needs it. Use the original fixed-case grader unchanged for comparability and expose unsupported successful guesses as a secondary statistic.

## Named commands and evidence access

The action grammar uses validated commands with IDs from the most recent list. This removes arbitrary letters and makes the transcript easier to inspect. It still exposes a sequence of tool descriptions and a fixed grammar. We reverse only the descriptions to test one source of ordering sensitivity.

The read-only FastAPI application and standalone HTML share a single renderer. They load checked, synthetic recordings. No endpoint executes a model or accepts a path. Keep inference offline and separate from presentation. No database server is needed for this volume.
