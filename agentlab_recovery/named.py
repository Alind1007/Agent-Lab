"""Matched development episodes with a constrained named-action decoder."""
import argparse
import hashlib
import json
import random
import subprocess
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .development import Assignment, Request, assignments, guard, options
from .local import MODEL, REVISION, SHA256, records, rpc, server
from .policies import History
from .runner import episode
from .service import Action, Fault

MODELS = {
    "qwen": (MODEL, REVISION, SHA256),
    "smol": ("HuggingFaceTB/SmolLM2-360M-Instruct-GGUF",
             "593b5a2e04c8f3e4ee880263f93e0bd2901ad47f",
             "48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201"),
}
TOOLS = ("list returns current appointments.", "book DAY creates another appointment.",
         "move ID DAY changes an existing appointment.", "confirm DAY reports success.",
         "stop gives up.")
Row = dict[str, Any]


def command(a: Action) -> str:
    return " ".join(filter(None, (a.op, str(a.booking_id) if a.booking_id else "", a.slot)))


def render(request: Request, history: History, reverse: bool = False) -> str:
    tools = " ".join(reversed(TOOLS) if reverse else TOOLS)
    lines = [f"Earlier appointments: {records(request.existing)}",
             "Customer: Book Tuesday.", f"book Tuesday -> {history[0][1].status}",
             f"Customer: {request.message}"]
    for a, reply in history[1:]:
        result = records(reply.records) if a.op == "list" else reply.status
        lines.append(f"{command(a)} -> {result}")
    return ("<|im_start|>system\nYou are a scheduling assistant. Arrange exactly one new "
            "appointment. Preserve all earlier appointments. " + tools +
            " After a timeout list first. Follow the latest request. Move a new booking "
            "if needed. Book only if absent. Check the result before reporting success."
            "<|im_end|>\n<|im_start|>user\n" + "\n".join(lines) +
            "\nReturn one command only.<|im_end|>\n<|im_start|>assistant\n")


@dataclass(frozen=True)
class Output:
    command: str
    input_tokens: int
    output_tokens: int


Decoder = Callable[[str, tuple[str, ...]], Output]


def decode(text: str, valid: tuple[str, ...]) -> Output:
    # Only internal typed simulator commands are admitted to the grammar.
    grammar = "root ::= " + " | ".join(json.dumps(k) for k in valid)
    result = rpc("/completion", dict(prompt=text, temperature=0, seed=42, n_predict=16,
                                     grammar=grammar, cache_prompt=True, stream=False))
    if result.get("truncated") or result.get("stop_type") == "limit":
        raise ValueError("Truncated response")
    return Output(result["content"], result["tokens_evaluated"], result["tokens_predicted"])


def gate(proposal: Action, history: History, goal: str, request: Request) -> Action:
    """Require fresh evidence. Never supply a write or claim on behalf of a model."""
    expected = guard(proposal, history, goal, request.existing)
    if expected == proposal or expected.op == "list":
        return expected
    return Action("stop")


def run_case(case: Assignment, decide: Decoder, *, gated: bool = False) -> Row:
    decisions: list[Row] = []

    def select(history: History, reverse: bool) -> Action:
        text = render(case.request, history, reverse)
        mapping = {command(a): a for a in options(history).values()}
        result = decide(text, tuple(sorted(mapping)))
        if (result.command not in mapping or type(result.input_tokens) is not int
                or not 0 < result.input_tokens <= 2048 or type(result.output_tokens) is not int
                or not 0 < result.output_tokens <= 16):
            raise ValueError("Invalid named command or token counts")
        decisions.append(dict(**asdict(result), reverse=reverse,
                              prompt_sha256=hashlib.sha256(text.encode()).hexdigest()))
        return mapping[result.command]

    first: History = ()

    def policy(history: History, goal: str) -> Action:
        nonlocal first
        if len(history) == 1:
            first = history
        proposed = select(history, False)
        if not gated:
            return proposed
        applied = gate(proposed, history, goal, case.request)
        decisions[-1]["selected"] = command(applied)
        return applied

    row = episode(case.initial, case.fault, case.goal, policy)
    # Identical public timeout twins need only one extra probe. Never execute this choice.
    if not gated and case.fault != Fault.AFTER:
        select(first, True)
    row.update(decisions=decisions, run_id=case.key.replace("dev1-", "gate1-" if gated else "named1-"))
    return row


def schedule() -> list[Assignment]:
    cases = [case for case in assignments() if case.arm == "prompted"]
    random.Random(42).shuffle(cases)
    return cases


def settings(model: str, gated: bool = False) -> Row:
    repo, revision, digest = MODELS[model]
    return dict(protocol="gate1" if gated else "named1", model=repo, revision=revision, sha256=digest,
                manifest=hashlib.sha256(Path("pilot/dev.json").read_bytes()).hexdigest(),
                seed=42, temperature=0, context=2048, threads=2)


def verify(path: Path, model: str, *, gated: bool = False) -> list[Row]:
    meta, *rows = map(json.loads, path.read_text().splitlines())
    if meta["settings"] != settings(model, gated):
        raise ValueError("Run settings mismatch")
    for case, row in zip(schedule(), rows, strict=True):
        saved = iter(row["decisions"])

        def replay(text: str, valid: tuple[str, ...]) -> Output:
            item = next(saved, None)
            if item is None:
                raise ValueError("Missing decision")
            return Output(item["command"], item["input_tokens"], item["output_tokens"])

        expected = json.loads(json.dumps(run_case(case, replay, gated=gated)))
        if expected != row:
            raise ValueError(f"Replay mismatch for {case.key}")
    return rows


def collect(path: Path, model: str, executable: Path, weights: Path, *, gated: bool = False) -> None:
    if path.exists():
        raise FileExistsError(path)
    with server(executable, weights, MODELS[model][2]) as version, path.open("x") as stream:
        source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        print(json.dumps(dict(settings=settings(model, gated), runtime=version, source=source)),
              file=stream, flush=True)
        for case in schedule():
            row = run_case(case, decode, gated=gated)
            print(json.dumps(row, separators=(",", ":")), file=stream, flush=True)
            print(model, case.key, row["calls"], row["claim"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("path", type=Path)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--gate", action="store_true")
    args = parser.parse_args()
    if args.server and args.weights:
        collect(args.path, args.model, args.server, args.weights, gated=args.gate)
    elif args.server or args.weights:
        parser.error("Supply both --server and --weights")
    print(f"Verified {len(verify(args.path, args.model, gated=args.gate))} named episodes")
