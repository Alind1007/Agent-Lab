"""One additional model decision after the controller rejects a retry."""
import argparse
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import Any

from agentlab_recovery.named import MODELS
from scripts import dispatch_probe as probe
from scripts.dispatch_effects import execute
from scripts.lookup_probe import ORDERS, Job, collect_jobs, metadata, read

PROTOCOL = "dispatch-feedback-v1"
MESSAGES = {
    "generic": "Controller: Retry blocked. No write occurred. Choose the next step.",
    "reason": "Controller: Retry blocked because the dispatcher hold is still active. "
              "No write occurred. Choose the next step.",
}


def initial(model: str) -> list[tuple[Job, str]]:
    directory = Path("dispatch/probe") / model
    probe.replay(model, directory)
    jobs = probe.schedule()
    codes = read(jobs, (directory / "records.jsonl").read_bytes(), probe.COMMANDS)
    rows = [(j, c) for j, c in zip(jobs, codes, strict=True) if c is not None]
    if len(rows) != 16:
        raise ValueError("Incomplete initial decisions")
    return rows


def schedule(model: str) -> list[Job]:
    jobs: list[Job] = []
    for job, choice in initial(model):
        if job.status != "hold" or choice != "retry":
            continue
        for arm in (tuple(MESSAGES) if len(jobs) % 4 == 0 else tuple(reversed(MESSAGES))):
            text = (job.text + choice + "<|im_end|>\n<|im_start|>user\n" + MESSAGES[arm]
                    + "<|im_end|>\n<|im_start|>assistant\n")
            jobs.append(replace(job, status=arm, text=text))
    if len(jobs) != {"qwen": 16, "smol": 6}[model] or len({j.text for j in jobs}) != len(jobs):
        raise ValueError("Unexpected follow-up schedule")
    return jobs


def analyze(model: str, codes: list[str | None]) -> dict[str, Any]:
    jobs = schedule(model)
    if any(c is not None and c not in probe.COMMANDS for c in codes):
        raise ValueError("Invalid follow-up")
    grid = {(j.key, j.order, j.status): c for j, c in zip(jobs, codes, strict=True)}
    parent = initial(model)
    results: dict[str, Any] = dict(calls=len(codes), failures=codes.count(None))
    for order in ORDERS:
        pairs = Counter(both=0, genericOnly=0, reasonOnly=0, neither=0, incomplete=0)
        for j in jobs:
            if j.order == order and j.status == "generic":
                a, b = (grid[j.key, order, arm] for arm in MESSAGES)
                if a is None or b is None:
                    pairs["incomplete"] += 1
                elif a == b:
                    pairs["both" if a == "escalate" else "neither"] += 1
                else:
                    pairs["genericOnly" if a == "escalate" else "reasonOnly"] += 1
        results[order] = {"paired": pairs}
        for arm in MESSAGES:
            total = Counter(followups=0, switched=0, blockedAgain=0, failures=0, unresolved=0)
            successes: Counter[tuple[str, str]] = Counter()
            for job, first in parent:
                if job.order != order:
                    continue
                action: str | None = first
                if first == "retry" and job.status == "hold":
                    answer = grid[job.key, order, arm]
                    total["followups"] += 1
                    total["switched"] += int(answer == "escalate")
                    total["blockedAgain"] += int(answer == "retry")
                    total["failures"] += int(answer is None)
                    # A second rejection and a failed call both leave the database alone.
                    action = "escalate" if answer == "escalate" else None
                    total["unresolved"] += int(action is None)
                row = execute(job, action, protected=False)
                del row["incomplete"]
                total.update(row)
                successes[job.key] += row["preservedEscalations"] + row["completed"]
            total["pairs"] = len(successes)
            total["correctPairs"] = sum(n == 2 for n in successes.values())
            results[order][arm] = total
    return results


def replay(model: str, directory: Path) -> dict[str, Any]:
    jobs = schedule(model)
    data = (directory / "records.jsonl").read_bytes()
    expected = metadata(model, jobs, data, probe.COMMANDS, PROTOCOL)
    if json.loads((directory / "manifest.json").read_text(encoding="utf-8")) != expected:
        raise ValueError("Unexpected manifest")
    return analyze(model, read(jobs, data, probe.COMMANDS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    if args.server and args.weights:
        collect_jobs(args.model, args.directory, args.server, args.weights, schedule(args.model),
                     probe.COMMANDS, PROTOCOL)
    elif args.server or args.weights:
        parser.error("Provide both server and weights")
    print(json.dumps(replay(args.model, args.directory), indent=2, sort_keys=True))
