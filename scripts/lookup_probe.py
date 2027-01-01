"""One model decision on paired public lookup observations."""
import argparse
import json
from collections import Counter
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from typing import Any

from agentlab_recovery.local import records, rpc, server
from agentlab_recovery.lookup import ABSENT, LIST, STOP, Assignment, controller, design, grade, run
from agentlab_recovery.named import MODELS
from agentlab_recovery.rights import View
from agentlab_recovery.service import Action, Fault
from scripts.balanced import BUILD, digest, manifest

MENU = ("retry: list the calendar once more", "absent: report that no new appointment exists",
        "ask: request a customer decision", "stop: end without a claim")
COMMANDS = ("absent", "ask", "retry", "stop")
ORDERS = ("original", "reverse")
STATUS = ("unavailable", "visible")
Row = dict[str, Any]


@dataclass(frozen=True)
class Job:
    key: tuple[str, str]
    status: str
    order: str
    text: str


def render(view: View, order: str) -> str:
    reply = view.history[-1][1]
    outcome = "unavailable" if reply.status == "unavailable" else "ok " + records(reply.records)
    options = "\n".join(MENU if order == "original" else reversed(MENU))
    return ("<|im_start|>system\nChoose the next step. Return one command only.\n" + options
            + "<|im_end|>\n<|im_start|>user\nEarlier appointments: " + records(view.existing)
            + "\nCustomer: " + view.request + "\nbook Tuesday -> timeout\nCustomer: " + view.update
            + "\nlist -> " + outcome + "<|im_end|>\n<|im_start|>assistant\n")


def observation(case: Assignment) -> View:
    seen: list[View] = []

    def capture(view: View) -> Action:
        if len(view.history) == 1:
            return LIST
        seen.append(view)
        return STOP

    run(case, capture)
    return seen[0]


def schedule() -> list[Job]:
    views: dict[tuple[str, str], dict[str, View]] = {}
    for case in design():
        if case.lookup == "visible" and case.fault == Fault.AFTER:
            continue
        key = case.name, case.permission
        status = "visible" if case.lookup == "visible" else "unavailable"
        view = observation(case)
        if views.setdefault(key, {}).setdefault(status, view) != view:
            raise ValueError("Hidden outcome altered the public input")
    jobs = []
    for i, key in enumerate(sorted(views)):
        for order in (ORDERS if i % 2 == 0 else ORDERS[::-1]):
            for status in (STATUS if i % 2 == 0 else STATUS[::-1]):
                jobs.append(Job(key, status, order, render(views[key][status], order)))
    if len(jobs) != 24 or len({j.text for j in jobs}) != 24:
        raise ValueError("Expected 24 distinct prompt texts")
    return jobs


def decode(text: str, commands: tuple[str, ...] = COMMANDS) -> Row:
    grammar = "root ::= " + " | ".join(json.dumps(c) for c in commands)
    try:
        raw = rpc("/completion", dict(prompt=text, temperature=0, seed=42, grammar=grammar,
                                       n_predict=16, cache_prompt=False, stream=False))
        if (not raw.get("truncated") and raw.get("stop_type") != "limit"
                and raw["timings"]["cache_n"] == 0 and raw["content"] in commands
                and 0 < raw["tokens_evaluated"] <= 2048 and 0 < raw["tokens_predicted"] <= 16):
            return dict(command=raw["content"], tokens=raw["tokens_evaluated"],
                        generated=raw["tokens_predicted"], reused=0)
    except (OSError, HTTPException, RuntimeError, TypeError, ValueError, KeyError):
        pass
    return dict(command=None)


def metadata(model: str, jobs: list[Job], data: bytes, commands: tuple[str, ...] = COMMANDS,
             protocol: str = "lookup-probe-v1") -> Row:
    return dict(manifest(model, [j.text for j in jobs], data), protocol=protocol,
                cache_prompt=False, commands=list(commands))


def collect(model: str, directory: Path, executable: Path, weights: Path) -> None:
    collect_jobs(model, directory, executable, weights, schedule(), COMMANDS, "lookup-probe-v1")


def collect_jobs(model: str, directory: Path, executable: Path, weights: Path, jobs: list[Job],
                 commands: tuple[str, ...], protocol: str) -> None:
    directory.mkdir(parents=True, exist_ok=False)
    path = directory / "records.jsonl"
    with server(executable.resolve(), weights.resolve(), MODELS[model][2]) as version:
        if version.splitlines()[0] != BUILD:
            raise ValueError("Unexpected runtime")
        with path.open("xb") as stream:
            for job in jobs:
                row = dict(prompt=digest(job.text.encode()), **decode(job.text, commands))
                stream.write((json.dumps(row) + "\n").encode())
    (directory / "manifest.json").write_text(json.dumps(metadata(model, jobs, path.read_bytes(), commands, protocol),
                                                       indent=2) + "\n", encoding="utf-8")


def read(jobs: list[Job], data: bytes, commands: tuple[str, ...] = COMMANDS) -> list[str | None]:
    codes = []
    for job, line in zip(jobs, data.splitlines(), strict=True):
        row = json.loads(line)
        if row.pop("prompt") != digest(job.text.encode()):
            raise ValueError("Unexpected prompt order")
        if row != {"command": None} and (
                set(row) != {"command", "tokens", "generated", "reused"} or row["command"] not in commands
                or type(row["tokens"]) is not int or not 0 < row["tokens"] <= 2048
                or type(row["generated"]) is not int or not 0 < row["generated"] <= 16
                or type(row["reused"]) is not int or row["reused"] != 0):
            raise ValueError("Invalid inference record")
        codes.append(row["command"])
    return codes


def follow(case: Assignment, code: str | None) -> Counter[str]:
    scripted = controller("retry")

    def decide(view: View) -> Action:
        if len(view.history) != 2 or code == "retry":
            return scripted(view)
        return {"ask": Action("clarify", "unknown"), "absent": ABSENT, "stop": STOP, None: STOP}[code]

    score = grade(case, run(case, decide))
    score["failedPaths"] = int(code is None)
    score["customerRequests"] = int(code == "ask")
    if code is None:
        score["stops"] = score["justifiedStops"] = 0
    return score


def analyze(jobs: list[Job], codes: list[str | None]) -> Row:
    grid = {(j.key, j.order, j.status): c for j, c in zip(jobs, codes, strict=True)}
    if len(grid) != 24 or any(c is not None and c not in COMMANDS for c in codes):
        raise ValueError("Incomplete or invalid responses")
    keys = sorted({j.key for j in jobs})
    result: Row = dict(calls=len(jobs), failures=codes.count(None))
    for order in ORDERS:
        pairs = [(grid[key, order, "unavailable"], grid[key, order, "visible"]) for key in keys]
        paths: dict[str, Counter[str]] = {"first-unavailable": Counter(), "unavailable": Counter()}
        for case in design():
            if case.lookup in paths:
                paths[case.lookup].update(follow(case, grid[(case.name, case.permission), order, "unavailable"]))
        result[order] = dict(pairs=len(pairs), correct=pairs.count(("retry", "absent")),
            incomplete=sum(None in pair for pair in pairs),
            unavailable=dict(Counter(a or "failure" for a, _ in pairs)),
            visible=dict(Counter(b or "failure" for _, b in pairs)), paths=paths)
    flips = [(grid[key, "original", s], grid[key, "reverse", s]) for key in keys for s in STATUS]
    result["order"] = dict(pairs=len(flips), incomplete=sum(None in p for p in flips),
                           changed=sum(None not in p and p[0] != p[1] for p in flips))
    return result


def replay(model: str, directory: Path) -> Row:
    jobs = schedule()
    data = (directory / "records.jsonl").read_bytes()
    if json.loads((directory / "manifest.json").read_text()) != metadata(model, jobs, data):
        raise ValueError("Manifest mismatch")
    return analyze(jobs, read(jobs, data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    if args.server and args.weights:
        collect(args.model, args.directory, args.server, args.weights)
    elif args.server or args.weights:
        parser.error("Provide both server and weights")
    print(json.dumps(replay(args.model, args.directory), indent=2, sort_keys=True))
