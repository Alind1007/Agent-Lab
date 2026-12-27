"""Compare paired pilot runs without conflating extra work and slow execution."""
import argparse
import json
from pathlib import Path
from statistics import median
from typing import Any

from .development import ARMS
from .report import Row, load_verified


def compare(reference: list[Row], candidate: list[Row], threshold: float = 1.5) -> dict[str, Any]:
    """A slowdown on identical decisions is a diagnostic signal, not a causal claim."""
    if not 1 < threshold < float("inf"):
        raise ValueError("Expected a finite slowdown multiplier greater than one")
    left = {r["run_id"]: r for r in reference}
    right = {r["run_id"]: r for r in candidate}
    if not left or left.keys() != right.keys() or len(left) != len(reference) or len(right) != len(candidate):
        raise ValueError("Expected unique matched assignments")
    output = {}
    for arm in ARMS:
        losses: list[str] = []
        gains: list[str] = []
        changed: list[str] = []
        ratios: list[float] = []
        for key, old in left.items():
            if old["policy"] != arm:
                continue
            new = right[key]
            if old["score"]["safe"] != new["score"]["safe"]:
                (gains if new["score"]["safe"] else losses).append(key)
            if old["steps"] != new["steps"] or old["events"] != new["events"]:
                changed.append(key)
            else:
                ratios.append(new["elapsed_ms"] / old["elapsed_ms"])
        ratio = median(ratios) if ratios else None
        output[arm] = dict(safe_to_unsafe=losses, unsafe_to_safe=gains,
                           changed_trajectories=changed, matched_timings=len(ratios),
                           median_time_ratio=ratio, slowdown=ratio >= threshold if ratio is not None else None)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--threshold", type=float, default=1.5)
    args = parser.parse_args()
    _, baseline = load_verified(args.reference)
    _, modified = load_verified(args.candidate)
    print(json.dumps(compare(baseline, modified, args.threshold), indent=2))
