"""Matched CPU pilot with deterministic replay of recorded model choices."""
import argparse
import hashlib
import json
import math
import random
import subprocess
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .development import Assignment, assignments, guard, options
from .local import MODEL, REVISION, SHA256, Choice, choose, prompt, server
from .policies import History
from .runner import episode
from .service import Action


def trial(case: Assignment, decide: Callable[[str, str], Choice]) -> dict[str, Any]:
    steps: list[dict[str, Any]] = []

    def policy(history: History, goal: str) -> Action:
        menu = options(history)
        text = prompt(case.request, history, menu, case.arm == "prompted")
        choice = decide(text, "".join(menu))
        if (not isinstance(choice.letter, str) or choice.letter not in menu
                or type(choice.input_tokens) is not int or choice.input_tokens <= 0
                or type(choice.output_tokens) is not int or choice.output_tokens != 1):
            raise ValueError("Invalid structured response")
        proposed = menu[choice.letter]
        actual = (guard(proposed, history, goal, case.request.existing)
                  if case.arm == "guarded" else proposed)
        steps.append(dict(choice=asdict(choice), proposed=asdict(proposed), applied=asdict(actual),
                          prompt_sha256=hashlib.sha256(text.encode()).hexdigest()))
        return actual

    result = episode(case.initial, case.fault, case.goal, policy)
    result.update(run_id=case.key, policy=case.arm, message=case.request.message, steps=steps)
    return result


def schedule() -> list[Assignment]:
    rows = assignments()
    random.Random(42).shuffle(rows)
    return rows


def verify(folder: Path) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in (folder / "episodes.jsonl").read_text().splitlines()]
    for case, row in zip(schedule(), rows, strict=True):
        if row.get("run_id") != case.key:
            raise ValueError(f"Assignment mismatch for {case.key}")
        saved = iter(row["steps"])

        def recorded(text: str, alphabet: str) -> Choice:
            entry = next(saved, None)
            if entry is None:
                raise ValueError(f"Missing recorded choice for {case.key}")
            return Choice(**entry["choice"])

        expected = trial(case, recorded)
        elapsed = row["elapsed_ms"]
        if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed <= 0:
            raise ValueError("Bad timing")
        expected["elapsed_ms"] = row["elapsed_ms"]
        if json.loads(json.dumps(expected)) != row:
            raise ValueError(f"Replay mismatch for {case.key}")
    return rows


def run(folder: Path, executable: Path, weights: Path) -> None:
    if folder.exists():
        raise FileExistsError("Choose a new directory to preserve previous runs")
    with server(executable, weights) as version:
        folder.mkdir(parents=True)
        metadata = dict(model=MODEL, revision=REVISION, sha256=SHA256, runtime=version,
                        manifest=hashlib.sha256(Path("pilot/dev.json").read_bytes()).hexdigest(),
                        source=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                        temperature=0, seed=42, threads=2, context=2048)
        (folder / "run.json").write_text(json.dumps(metadata, indent=2) + "\n")
        with (folder / "episodes.jsonl").open("x") as stream:
            for i, case in enumerate(schedule(), 1):
                start = time.perf_counter()
                row = trial(case, choose)
                row["elapsed_ms"] = round(1000 * (time.perf_counter() - start), 3)
                stream.write(json.dumps(row, separators=(",", ":")) + "\n")
                stream.flush()
                print(i, case.key, row["calls"], row["elapsed_ms"], flush=True)
    verify(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    if args.server and args.weights:
        run(args.folder, args.server, args.weights)
    elif args.server or args.weights:
        parser.error("Supply both --server and --weights")
    else:
        print(f"Verified {len(verify(args.folder))} assignments")
