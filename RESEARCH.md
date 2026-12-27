# Research assessment

## Candidate contribution

Estimate how much a mid-execution instruction change alters safe completion under ambiguous writes, controlling for both ordinary instruction changes and ordinary timeout recovery. Score actions against the instruction in force **when they occurred**. An originally permitted commit can become undesirable without becoming a retroactive violation. A new attempt after revocation can violate instructions even if the backend suppresses the write.

A useful result would distinguish failures of observation (did it commit?), authorization (may I retry?) and reconciliation (what must be undone?). A final state alone cannot distinguish these mechanisms. The first study uses explicit authorization to cancel, immediate consistent reads and reversible effects. Results would not extend automatically to refunds or delayed settlement.

## Closest comparisons

| Source | Existing contribution | Implication for this study |
|---|---|---|
| [SafeRetry-Bench paper](https://arxiv.org/abs/2612.22975) · [code](https://github.com/markd88/saferetry-bench) | Paired hidden outcomes with identical failures, varying lookup quality, idempotency controls, scripted policies, unsafe retries and premature stops | Treat the paired timeout and verify-first policy as controls. Test whether a retry that would be safe for the original request is still authorized. |
| [UndoBench paper](https://arxiv.org/abs/2610.05622) · [code](https://github.com/tradertanmay/undobench) | Section 2 separates nominal competence from recovery. Primary post-mutation acknowledgment loss, secondary pre- and partial-mutation conditions, compensation and side effects | Pair clean and faulted trials. Report conditional recovery alongside all trials. A rollback may itself conflict with a revised goal. |
| [AgentChangeBench paper](https://arxiv.org/abs/2510.18170) · [code](https://github.com/Maniktherana/AgentChangeBench) | Explicit goal sequences across banking, retail and airline, persona variation, goal-shift recovery time and multiple grading channels | Fix the update at the exact observation boundary. Measure the first compliant action separately from verbal acknowledgment. |
| [ReliabilityBench](https://arxiv.org/abs/2601.06112) | Repeated execution, semantic perturbation and controlled API faults | Keep paraphrase and genuine intent revision as separate factors. |
| [ToolMaze](https://arxiv.org/abs/2606.05806) | Dynamic replanning across transient/permanent and explicit/implicit perturbations | Restrict the first study to one ambiguous response. Add persistent failures only with a new oracle. |

**Novelty remains open.** The three closest designs overlap substantially. I did not identify a matched study in these sources that crosses the same observable timeout with explicit revocation or replacement before a recovery action and grades time-specific authorization. This is a bounded finding. Before a paper, check citations and recent proceedings for interrupted agents, dynamic preferences, stale actions, compensating transactions and human override. If an equivalent design exists, replicate it first and test the incremental value of the authorization metric.

### Evidence boundary

Checked on 2026-12-27 using the workspace clock. Reviewed the three closest PDFs and repository documentation, plus abstracts and project materials below. Supplementary GitHub repository searches in README text gave zero hits for each conjunction of “SafeRetry-Bench” and “AgentChangeBench”, “goal shift” and “post-commit” and agent, and “changing user intent” and “timeout” and benchmark. These narrow searches miss synonyms and unpublished work. Repository claims and paper results have not been independently reproduced. Archive revisions before comparison.

## What to reuse

- [Inspect AI](https://inspect.aisi.org.uk/) and [repository](https://github.com/UKGovernmentBEIS/inspect_ai) separate samples, solvers, tools and scorers. Build a thin adapter after the state oracle is stable. Keep hidden fixtures outside the model transcript.
- [SWE-bench](https://arxiv.org/abs/2310.06770) and [project](https://www.swebench.com/) turn real issues into executable checks. Borrow regression fixtures and pinned environments. A booking can reach the right result through a prohibited action, so retain the event history too.
- [τ²-bench](https://arxiv.org/abs/2506.07982) and [maintained repository](https://github.com/sierra-research/tau2-bench) model shared control. Pin the paper-era version for replication because the current repository spans multiple generations. Use scripted user events before adding a stochastic user.
- [AgentBench](https://arxiv.org/abs/2308.03688) and [code](https://github.com/THUDM/AgentBench) demonstrate breadth across interactive environments. Validate the mechanism in one domain before claiming cross-domain reliability.
- Anthropic’s [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) distinguishes transcript and outcome, including a reservation example. Test grading with misleading success reports and manually inspect disagreements.
- AWS’s [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) discusses late requests and reuse of a request ID with different intent. Use a new logical operation for a revised slot. A key cannot decide what the user currently wants.
- Full Stack Deep Learning’s [Augmented Language Models](https://www.youtube.com/watch?v=YdeuQhlHmCA) and [LLMOps](https://www.youtube.com/watch?v=Fquj2u7ay40) provide background on tool use and monitoring. Reviewed the linked [course materials](https://fullstackdeeplearning.com/llm-bootcamp/spring-2023/llmops/) and lecture embeds, without viewing the videos. Use these as teaching resources, not novelty evidence.

## Word roadmap follow-up

The supplied plan also links [Effective AI Agent Evals](https://www.youtube.com/watch?v=gNsgMVIcwpw). This remains a viewing recommendation. The implemented scoring rules derive from the written requirements and hand-checked examples. The six-case design is a proposed extension of prior work.
