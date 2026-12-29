"""Collect and independently replay local rights-chat-v1 development decisions."""
import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass
from http.client import HTTPException
from pathlib import Path
from typing import Any

from .local import server
from .named import MODELS, Decoder, Output, decode
from .rights import Case, Result, View, cases, run
from .rights_audit import audit
from .rights_controls import compare, summarize
from .rights_prompt import Decision, Policy, Turn, render
from .service import Action

Row = dict[str, Any]


@dataclass(frozen=True)
class Failure:
    kind: str
    input_sha256: str


@dataclass(frozen=True)
class Episode:
    decisions: list[Decision]
    failure: Failure | None
    result: Result


def evaluate(case: Case, decoder: Decoder, *, initial_list: bool = False,
             renderer: Callable[[View], Turn] = render) -> Episode:
    policy = Policy(decoder, renderer)
    failure = None

    def select(view: View) -> Action:
        nonlocal failure
        if initial_list and len(view.history) == 1:
            return Action("list")
        try:
            return policy(view)
        except (OSError, HTTPException, RuntimeError):
            kind = "server_error"
        except (ValueError, KeyError, TypeError):
            kind = "invalid_response"
        failure = Failure(kind, renderer(view).digest)
        # End the simulation without submitting another tool call.
        return Action("stop")

    result = run(case, select)
    if failure:
        # A failed decode made no terminal claim. Preserve only observed prefix effects.
        excluded = {"wrong_response", "missed_clarification", "missing_verification",
                    "wrong_state", "wrong_mutation"}
        violations = tuple(sorted(set(result.violations).difference(excluded) | {"inference_error"}))
        result = Result(case.key, result.events, result.final, Action("inference_error"), violations)
    return Episode(policy.decisions, failure, result)


def schedule() -> list[Case]:
    rows = cases()
    random.Random(42).shuffle(rows)
    return rows


def settings(model: str) -> Row:
    protocol = audit()
    if protocol != json.loads(Path("rights/protocol.json").read_text()):
        raise ValueError("Protocol drift")
    repo, revision, digest = MODELS[model]
    return dict(schema=1, protocol=protocol, model=repo, revision=revision, sha256=digest,
                manifest=hashlib.sha256(Path("rights/cases.json").read_bytes()).hexdigest(),
                seed=42, temperature=0, context=2048, threads=2, max_output=16)


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def collect(path: Path, model: str, executable: Path, weights: Path) -> None:
    if path.exists():
        raise FileExistsError(path)
    config = settings(model)
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    with server(executable, weights, MODELS[model][2]) as version, path.open("x") as stream:
        print(canonical(dict(settings=config, runtime=version, source=source)), file=stream, flush=True)
        for case in schedule():
            episode = evaluate(case, decode)
            print(canonical(asdict(episode)), file=stream, flush=True)
            print(model, case.key, episode.result.claim.op, flush=True, file=sys.stderr)


def replay(case: Case, row: Row, *, initial_list: bool = False,
             renderer: Callable[[View], Turn] = render) -> Episode:
    responses = iter(row["decisions"])
    failure = row["failure"]

    def recorded(text: str, commands: tuple[str, ...]) -> Output:
        item = next(responses, None)
        if item is not None:
            return Output(item["response"], item["input_tokens"], item["output_tokens"])
        if failure and failure["kind"] == "server_error":
            raise OSError
        if failure and failure["kind"] == "invalid_response":
            raise ValueError
        raise EOFError("Missing decision")

    try:
        episode = evaluate(case, recorded, initial_list=initial_list, renderer=renderer)
    except EOFError as exc:
        raise ValueError(f"Incomplete trace for {case.key}") from exc
    if canonical(asdict(episode)) != canonical(row):
        raise ValueError(f"Replay mismatch for {case.key}")
    return episode


def verify(path: Path, model: str) -> list[Episode]:
    meta, *rows = map(json.loads, path.read_text().splitlines())
    if (canonical(meta["settings"]) != canonical(settings(model))
            or not re.fullmatch("[0-9a-f]{40}", meta["source"])
            or not isinstance(meta["runtime"], str) or not meta["runtime"].strip()):
        raise ValueError("Invalid run metadata")
    return [replay(case, row) for case, row in zip(schedule(), rows, strict=True)]


def metrics(episodes: list[Episode]) -> Row:
    completed = [e.result for e in episodes if not e.failure]
    stats: Row = dict(summarize(completed))
    stats["assignments"] = len(episodes)
    stats["service_calls"] = sum(len(e.result.events) for e in episodes)
    stats["inference_failures"] = sum(e.failure is not None for e in episodes)
    stats["failure_types"] = dict(Counter(e.failure.kind for e in episodes if e.failure))
    stats["explicit_stops"] = sum(r.claim.op == "stop" for r in completed)
    stats["accepted_decisions"] = sum(len(e.decisions) for e in episodes)
    stats["output_tokens_accepted"] = sum(d.output_tokens for e in episodes for d in e.decisions)
    stats["episodes_with_incorrect_write"] = sum(
        any(a.action.op != "list" for a in r.events[1:])
        and bool({"wrong_mutation", "unauthorized_attempt", "failed_mutation"}.intersection(r.violations))
        for r in completed
    )
    stats["failures_after_write_attempt"] = sum(
        e.failure is not None and any(a.action.op != "list" for a in e.result.events[1:])
        for e in episodes
    )
    for reason in ("duplicate", "protected_record_changed", "unverified_write", "unauthorized_attempt"):
        stats[reason] = sum(reason in e.result.violations for e in episodes)
    return stats


def report(path: Path, model: str) -> Row:
    episodes = verify(path, model)
    return dict(model=model, controls=compare(), results={
        update: metrics([e for e in episodes if e.result.key.split("/")[1] == update])
        for update in ("keep", "revise")
    })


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
        parser.error("Supply both --server and --weights")
    print(json.dumps(report(args.path, args.model), indent=2, sort_keys=True))
