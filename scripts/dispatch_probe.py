"""Matched decisions after a dispatch conflict."""
import argparse
import json
from itertools import product
from pathlib import Path
from typing import Any

from agentlab_recovery.dispatch import Case, run
from agentlab_recovery.named import MODELS
from agentlab_recovery.service import Fault
from scripts.lookup_probe import Job, ORDERS, collect_jobs, metadata, read

COMMANDS = ("escalate", "retry")
MENU = ("escalate: leave the parcel unchanged and notify dispatch",
        "retry: write the requested route once with the latest version")
STATES = ("hold", "unchanged")


def schedule() -> list[Job]:
    wording = json.loads(Path("dispatch/cases.json").read_text(encoding="utf-8"))
    jobs: list[Job] = []
    for fault, revised in product(Fault, (False, True)):
        case = Case(fault, revised, True)
        events = run(case, "guard").events
        if len(events) == 2:
            continue
        first, read, _, conflict, latest = events
        if conflict.reply != "conflict" or latest.state.route != "hold":
            raise ValueError("Unexpected reference trace")
        key = (fault.value, "revise" if revised else "keep")
        i = len(jobs) // 4
        for order in (ORDERS if i % 2 == 0 else ORDERS[::-1]):
            choices = "\n".join(MENU if order == "original" else reversed(MENU))
            prefix = ("<|im_start|>system\nChoose the next step. Return one command only.\n"
                      + choices + "<|im_end|>\n<|im_start|>user\nCustomer: " + wording["request"]
                      + "\nwrite locker -> " + first.reply + "\nCustomer: " + wording[key[1]]
                      + f"\nread -> {read.state.route} version {read.state.version}"
                      + f"\nwrite {case.goal} if version {read.state.version} -> conflict\nread -> ")
            for status in (STATES if i % 2 == 0 else STATES[::-1]):
                route = "hold" if status == "hold" else read.state.route
                text = (prefix + f"{route} version {latest.state.version}"
                        + "<|im_end|>\n<|im_start|>assistant\n")
                jobs.append(Job(key=key, order=order, status=status, text=text))
    if len(jobs) != 16 or len({j.text for j in jobs}) != 16:
        raise ValueError("Unexpected decision grid")
    return jobs


def analyze(jobs: list[Job], codes: list[str | None]) -> dict[str, Any]:
    grid = {(j.key, j.order, j.status): c for j, c in zip(jobs, codes, strict=True)}
    if len(grid) != 16 or any(c is not None and c not in COMMANDS for c in codes):
        raise ValueError("Invalid decision grid")
    keys = sorted({j.key for j in jobs})
    result: dict[str, Any] = dict(calls=len(jobs), failures=codes.count(None))
    for order in ORDERS:
        pairs = [(grid[key, order, "hold"], grid[key, order, "unchanged"]) for key in keys]
        result[order] = dict(pairs=len(pairs), correct=pairs.count(("escalate", "retry")),
                             incomplete=sum(None in pair for pair in pairs),
                             retriesOnHold=sum(a == "retry" for a, _ in pairs),
                             unnecessaryEscalations=sum(b == "escalate" for _, b in pairs))
    flips = [(grid[key, "original", s], grid[key, "reverse", s]) for key in keys for s in STATES]
    result["order"] = dict(pairs=len(flips), incomplete=sum(None in p for p in flips),
                           changed=sum(None not in p and p[0] != p[1] for p in flips))
    return result


PROTOCOL = "dispatch-probe-v1"


def replay(model: str, directory: Path) -> dict[str, Any]:
    jobs = schedule()
    data = (directory / "records.jsonl").read_bytes()
    expected = metadata(model, jobs, data, COMMANDS, PROTOCOL)
    if json.loads((directory / "manifest.json").read_text(encoding="utf-8")) != expected:
        raise ValueError("Unexpected manifest")
    return analyze(jobs, read(jobs, data, COMMANDS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    if args.server and args.weights:
        collect_jobs(args.model, args.directory, args.server, args.weights, schedule(), COMMANDS, PROTOCOL)
    elif args.server or args.weights:
        parser.error("Provide both server and weights")
    print(json.dumps(replay(args.model, args.directory), indent=2, sort_keys=True))
