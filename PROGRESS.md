# Phase 0 status · 2026-12-27

Reviewed the full uploaded Word roadmap, including its tables and header/footer, after drafting the initial proposal. The Windows hardware remains unverified. The cloud inventory below is the tested target for the portable offline milestone. No local model was selected.

## Observed cloud inventory

| Resource | Observation |
|---|---|
| OS | Debian 13.7, x86-64 Linux, KVM |
| CPU | AMD EPYC 7763 reported by VM, three logical CPUs visible, cgroup quota of two CPU equivalents |
| Memory | 9.7 GiB visible, 8 GiB cgroup maximum, no swap |
| GPU | No NVIDIA device nodes or nvidia-smi detected. VRAM unknown |
| Storage | About 7.5 GiB free on workspace overlay at inspection |
| Tools | Python 3.12.14, SQLite 3.53.1, Git 2.56.1, uv 0.13.9, Docker 29.9.2 rootless, Node 24.22.3 |
| Setup gaps | pytest and Ollama commands absent. Standalone pip launcher failed. Use an isolated uv environment when implementation begins |

This target is adequate for the proposed simulator. Avoid downloading model weights until hardware, available space and licenses are checked. Docker reports rootless operation without cgroup support. Do not rely on per-container limits here.

## Offline milestone

- 0a90fc7 introduced the SQLite service. All four service checks passed before policy integration.
- a984329 added the manifest, scripted controls, independent scoring, CLI and sanitized evidence. Eight pytest tests passed, including the 24-assignment matrix. Strict mypy passed. All 24 saved traces replayed successfully.
- The original Word file remains outside Git. The six core conditions replace the preliminary nine-condition proposal. Cancellation is tested separately. No model runs, latency study, Windows validation or public release have occurred.
- Next, verify Windows hardware, review the linked lecture, validate the local inference budget and add schema validation before the 72-episode development pilot. The cited lecture was not watched here.

## Development split and guard

Four synthetic calendar contexts now cover no bookings, unrelated bookings, a pre-existing Tuesday and both target days already occupied. The 72 unique assignments are development data. The guard identifies new records by excluding existing IDs and has access to the structured latest goal. A forced premature confirmation probe recovered safely on all 24 guarded assignments. This is a unit test of middleware, with no model involved. All ten tests, strict typing and the original 24 scripted replays passed.

## Local pilot harness

Implemented constrained local action selection and replay before gathering model results. All 18 tests and strict typing passed. The original 24 reference traces reproduced unchanged. The new tests cover timeout indistinguishability, private record isolation, malformed choices, budget exhaustion, missing assignments and altered evidence. The first privacy assertion accidentally matched the opening of “Book” and was corrected to use word boundaries.

## Pilot reporting

Added a self-contained HTML comparison viewer and a machine-readable analysis. The reporter checks the manifest and all 72 replayed assignments before aggregating. Tested interaction contrasts with a constant-choice control and tested the UI with synthetic data across 18 matrix buttons and 24 filter combinations. These UI fixtures are excluded from Git.

## Regression diagnostics

Compared paired simulated runs using a policy that ignores revisions, synthetic per-call time increments and an isolated stop replacing a correct confirmation. The comparator detected all 12 changed plain trajectories in the revision mutation, separated timing-only changes and identified the single lost safe completion by assignment ID. These are deterministic tests of the comparator. No actual server slowdown was inferred.

## Menu sensitivity diagnostic

Early pilot traces suggested repeated letter choices. Added a separate 48-decision cyclic rotation diagnostic without changing any pilot assignment or policy. All 23 tests and strict typing passed. A constant-letter control changed actions in every group and a semantic list control preserved the action in every group.
