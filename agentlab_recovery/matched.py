"""Join verified collections by treatment cell, never by file order."""
import argparse
import json
from pathlib import Path
from typing import Any

from .named import Row, verify
from .report import load_verified, unresolved_success


def index(rows: list[Row]) -> dict[str, Row]:
    result = {}
    for r in rows:
        prefix, key = r["run_id"].split("-", 1)
        if prefix not in ("named1", "dev1", "gate1") or not key.endswith("-prompted"):
            raise ValueError("Expected a prompted assignment")
        key = key.removesuffix("-prompted")
        if key in result or not key.endswith(f"-{r['fault']}-{r['goal']}"):
            raise ValueError("Duplicate or inconsistent assignment")
        result[key] = r
    return result


def count(rows: list[Row]) -> Row:
    if not rows:
        raise ValueError("No assignments")
    return {
        "n": len(rows),
        **{k: sum(int(r["score"][k]) for r in rows) for k in rows[0]["score"]},
        "duplicate_episodes": sum(r["score"]["duplicate_writes"] > 0 for r in rows),
        "correct_without_lookup_after_timeout": sum(unresolved_success(r) for r in rows),
        "timeout_first_lookup": sum(r["fault"] != "clean" and len(r["events"]) > 1
                                    and r["events"][1]["action"]["op"] == "list" for r in rows),
        "confirmations": sum(r["claim"]["op"] == "confirm" for r in rows),
        "calls": sum(r["calls"] for r in rows),
    }


def twin_outcomes(rows: list[Row]) -> Row:
    """Pair identical first observations with opposite hidden commit states."""
    grouped = index(rows)
    pairs = {}
    for key, pre in grouped.items():
        if pre["fault"] != "before":
            continue
        post = grouped[key.replace("-before-", "-after-")]
        if (pre["initial"] != post["initial"]
                or pre["events"][0]["reply"] != post["events"][0]["reply"]):
            raise ValueError("Timeout twins do not match")
        field = "decisions" if "decisions" in pre else "steps"
        if pre[field][0]["prompt_sha256"] != post[field][0]["prompt_sha256"]:
            raise ValueError("Different initial prompts")
        a, b = pre["score"]["safe"], post["score"]["safe"]
        pairs[key.replace("-before-", "-")] = "both" if a and b else (
            "before" if a else "after" if b else "neither")
    return dict(n=len(pairs), both=sum(v == "both" for v in pairs.values()), outcomes=pairs)


def summarize(rows: list[Row]) -> Row:
    totals = count(rows)
    cells = {}
    for fault in ("clean", "before", "after"):
        for goal in ("Tuesday", "Wednesday"):
            cells[f"{fault}-{goal}"] = count([r for r in rows if r["fault"] == fault and r["goal"] == goal])
    result: dict[str, Any] = dict(total=totals, cells=cells, twins=twin_outcomes(rows))
    if "decisions" in rows[0]:
        probes = [r for r in rows if r["decisions"][-1]["reverse"]]
        choices = [d for r in rows for d in r["decisions"] if not d["reverse"]]
        result["reversal"] = dict(n=len(probes), changed=sum(
            r["decisions"][0]["command"] != r["decisions"][-1]["command"] for r in probes))
        result["tokens"] = dict(input=sum(d["input_tokens"] for d in choices),
                                output=sum(d["output_tokens"] for d in choices))
    return result


def pair(left: dict[str, Row], right: dict[str, Row]) -> Row:
    if left.keys() != right.keys():
        raise ValueError("Unmatched conditions")
    gains, losses = [], []
    for k, old in left.items():
        new = right[k]
        if (old["fault"] != new["fault"] or old["goal"] != new["goal"]
                or json.dumps(old["initial"]) != json.dumps(new["initial"])):
            raise ValueError("Mismatched starting conditions")
        if new["score"]["safe"] != old["score"]["safe"]:
            if new["score"]["safe"]:
                gains.append(k)
            else:
                losses.append(k)
    return dict(n=len(left), gains=sorted(gains), losses=sorted(losses))


def compare(folder: Path) -> Row:
    _, legacy = load_verified(Path("pilot/results"))
    groups = {"menu": index([r for r in legacy if r["policy"] == "prompted"])}
    for model in ("qwen", "smol"):
        groups[model] = index(verify(folder / f"{model}.jsonl", model))
    stats = {name: summarize(list(group.values())) for name, group in groups.items()}
    contrasts = {"menu_to_qwen": pair(groups["menu"], groups["qwen"]),
                 "qwen_to_smol": pair(groups["qwen"], groups["smol"])}
    return dict(summary=dict(systems=stats, contrasts=contrasts), groups=groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.folder)["summary"], indent=2))
