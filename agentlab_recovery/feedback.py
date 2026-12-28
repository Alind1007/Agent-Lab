"""Fork the recorded E3 trajectory at its first veto without resampling its prefix."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from .development import Assignment, options
from .local import server
from .named import MODELS, Decoder, Output, Row, command, decode, gate, render, schedule, settings, verify
from .policies import History
from .runner import episode
from .service import Action

ARMS = ("generic", "specific")


def rejection(case: Assignment, history: History, veto: str, arm: str) -> str:
    if arm not in ARMS or history[-1][0].op != "list":
        raise ValueError("Expected a fresh observation and valid feedback arm")
    reason = "The command conflicts with the latest request or the calendar."
    if arm == "specific":
        protected = {b.id for b in case.request.existing}
        new = [b for b in history[-1][1].records if b.id not in protected]
        status = ", ".join(f"#{b.id} on {b.slot}" for b in new) or "none"
        reason = f"Requested day: {case.goal}. New appointments: {status}. Keep earlier records intact."
    return f"Rejected without effect: {veto}. {reason} Reconsider your next command."


def fork(case: Assignment, baseline: Row, arm: str, decide: Decoder) -> Row:
    prefix = baseline["decisions"]
    veto = prefix[-1]
    if (baseline["run_id"] != case.key.replace("dev1-", "gate1-")
            or veto["selected"] != "stop" or veto["command"] == "stop"):
        raise ValueError("Not a matching veto")
    continuation: list[Row] = []

    def policy(history: History, goal: str) -> Action:
        choices = {command(a): a for a in options(history).values()}
        text = render(case.request, history)
        if len(history) <= len(prefix) and not continuation:
            step = prefix[len(history) - 1]
            applied = gate(choices[step["command"]], history, goal, case.request)
            if (step["prompt_sha256"] != hashlib.sha256(text.encode()).hexdigest()
                    or command(applied) != step["selected"]):
                raise ValueError("Prefix mismatch")
            if len(history) < len(prefix):
                return applied
            note = rejection(case, history, veto["command"], arm)
            text = text.replace("Return one command only.", note + "\nReturn one command only.")
        answer = decide(text, tuple(sorted(choices)))
        if (answer.command not in choices or type(answer.input_tokens) is not int
                or type(answer.output_tokens) is not int or not 0 < answer.input_tokens <= 2048
                or not 0 < answer.output_tokens <= 16):
            raise ValueError("Invalid continuation")
        applied = gate(choices[answer.command], history, goal, case.request)
        continuation.append(dict(command=answer.command, selected=command(applied),
                                 prompt_sha256=hashlib.sha256(text.encode()).hexdigest(),
                                 input_tokens=answer.input_tokens, output_tokens=answer.output_tokens))
        return applied

    row = episode(case.initial, case.fault, case.goal, policy)
    if not continuation or json.loads(json.dumps(row["events"][:len(prefix)])) != baseline["events"]:
        raise ValueError("Did not recover the exact pre-veto state")
    row.update(parent=baseline["run_id"], arm=arm, continuation=continuation)
    return row


def branches(model: str) -> list[tuple[Assignment, Row, str]]:
    parents = verify(Path("named/gate") / f"{model}.jsonl", model, gated=True)
    jobs: list[tuple[Assignment, Row, str]] = []
    for case, parent in zip(schedule(), parents, strict=True):
        last = parent["decisions"][-1]
        if last["selected"] == "stop" and last["command"] != "stop":
            arms = ARMS if len(jobs) % 4 == 0 else ARMS[::-1]
            jobs.extend((case, parent, arm) for arm in arms)
    return jobs


def metadata(model: str) -> Row:
    digest = hashlib.sha256((Path("named/gate") / f"{model}.jsonl").read_bytes()).hexdigest()
    return dict(settings(model, True), protocol="feedback1", parent_sha256=digest)


def collect(path: Path, model: str, executable: Path, weights: Path) -> None:
    jobs = branches(model)
    if path.exists():
        raise FileExistsError(path)
    with server(executable, weights, MODELS[model][2]) as runtime, path.open("x") as stream:
        source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        print(json.dumps(dict(config=metadata(model), runtime=runtime, source=source)), file=stream)
        for case, parent, arm in jobs:
            row = fork(case, parent, arm, decode)
            print(json.dumps(row, separators=(",", ":")), file=stream, flush=True)


def replay(path: Path, model: str) -> list[Row]:
    info, *rows = map(json.loads, path.read_text().splitlines())
    if info["config"] != metadata(model):
        raise ValueError("Unexpected source")
    for (case, parent, arm), row in zip(branches(model), rows, strict=True):
        saved = iter(row["continuation"])

        def recorded(text: str, valid: tuple[str, ...]) -> Output:
            step = next(saved, None)
            if not step:
                raise ValueError("Missing continuation")
            return Output(step["command"], step["input_tokens"], step["output_tokens"])

        if json.loads(json.dumps(fork(case, parent, arm, recorded))) != row:
            raise ValueError("Feedback replay mismatch")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("path", type=Path)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    if args.server and args.weights:
        collect(args.path, args.model, args.server, args.weights)
    elif args.server or args.weights:
        parser.error("Supply both runtime paths")
    print(f"Verified {len(replay(args.path, args.model))} branches")
