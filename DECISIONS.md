# Proposed decisions

| Choice | Why | Revisit when |
|---|---|---|
| Keep AgentLab as a working title | [ServiceNow AgentLab](https://github.com/ServiceNow/AgentLab) already uses the [agentlab distribution](https://pypi.org/project/agentlab/) for BrowserGym research. Use agentlab_recovery internally to reduce confusion | Check distribution and repository names before release |
| Logical fault schedule | Wall-clock sleeps create flaky tests and can reveal the condition | Evaluate network timing in a separate study |
| SQLite per episode | Transactions and direct inspection make commit boundaries testable at low cost | Measure contention before introducing PostgreSQL |
| Deterministic oracle | Explicit goals and reversible actions permit exact labels | Add blinded human grading for ambiguous natural language |
| Delay idempotency keys | Automatic deduplication hides the failure mode under study | Add as a crossed intervention, binding keys to immutable payloads and logical operations |
| Local CPU first | The reference suite requires no GPU or external inference | Choose quantization and context after target inventory and memory measurements |
| Delay dashboard and Docker | The trace schema and reference outcomes should stabilize first | Package after clean command-line reproduction |
| No release yet | License, third-party data rights, privacy checks and publication approval remain open | Resolve before public distribution |
