"""Post hoc agreement and coverage controls for paired intent layouts."""
import argparse
import json
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from agentlab_recovery.named import MODELS
from agentlab_recovery.rights import cases
from scripts.balanced_replay import ROOT, Job, effects, schedule, verify


def compare(jobs: list[Job], codes: list[str | None], *, rotate: bool) -> dict[str, object]:
    # A block has five calls on identical text with one layout factor held fixed.
    blocks: dict[tuple[str, int], list[str | None]] = defaultdict(list)
    for job, code in zip(jobs, codes, strict=True):
        fixed = job.mapping if rotate else job.order
        blocks[job.update, fixed].append(job.meaning(code))
    if len(blocks) != 80 or any(len(block) != 5 for block in blocks.values()):
        raise ValueError("Expected eighty blocks of five")
    truth = {case.update: case.intent for case in cases()}
    table = effects()
    totals: Counter[str] = Counter()
    expected: Counter[str] = Counter()
    for (update, _), block in blocks.items():
        accepted = 0
        for a, b in combinations(block, 2):
            choice = a if a == b else None
            accepted += int(choice is not None)
            totals.update(table[update, choice])
            totals["correct"] += int(choice == truth[update])
            totals["accepted"] += int(choice is not None)
            totals["incomplete"] += int(None in (a, b))
        # For each accepted pair, select a uniformly random valid call from this
        # same block instead. Scale by 60, divisible by all valid counts 1..5.
        valid = [label for label in block if label is not None]
        for label in valid:
            weight = accepted * (60 // len(valid))
            for key, count in table[update, label].items():
                expected[key] += weight * count
            expected["correct"] += weight * int(label == truth[update])
        for key, count in table[update, None].items():
            expected[key] += 60 * (10 - accepted) * count
    return dict(pairs=800, agreement=dict(totals), randomNumerators=dict(expected), denominator=60)


def report(model: str, directory: Path) -> dict[str, object]:
    jobs = schedule()
    meta = json.loads((directory / "manifest.json").read_text())
    codes = verify(model, jobs, (directory / "answers.jsonl").read_bytes(), meta)
    return dict(position=compare(jobs, codes, rotate=True), mapping=compare(jobs, codes, rotate=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    args = parser.parse_args()
    print(json.dumps(report(args.model, ROOT / "balanced" / args.model), indent=2, sort_keys=True))
