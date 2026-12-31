"""Check local decode repeatability across process starts, context order and prefix reuse."""
import argparse
import json
from collections import Counter
from http.client import HTTPException
from itertools import product
from pathlib import Path
from typing import Any

from agentlab_recovery.local import rpc, server
from agentlab_recovery.named import MODELS
from scripts.balanced import BUILD, CODES, digest, manifest
from scripts.balanced_replay import schedule
from scripts.separator import plan

TARGETS = (256, 257, 311, 326)
ARMS = ("balanced", "separator")
Row = dict[str, Any]


def design() -> list[tuple[Row, str]]:
    jobs = schedule()
    sequence = plan(jobs)
    prior = {i: sequence[n-1][2] for n, (i, arm, _) in enumerate(sequence) if n and arm == "repeat"}
    rows = []
    for start, cache, arm in product(range(2), (False, True), ARMS):
        for lap, i in product(range(2), TARGETS):
            before = jobs[i-1].prompt if arm == "balanced" else prior[i]
            for role, text in (("prior", before), ("target", jobs[i].prompt)):
                meta = dict(start=start, cache=cache, arm=arm, lap=lap, index=i,
                            role=role, sha256=digest(text.encode()))
                rows.append((meta, text))
    return rows


def valid(row: Row) -> bool:
    if set(row) != {"code", "reused", "fresh"}:
        return False
    if row["code"] is None:
        return row["reused"] is None and row["fresh"] is None
    return (row["code"] in CODES and type(row["reused"]) is int and type(row["fresh"]) is int
            and row["reused"] >= 0 and row["fresh"] > 0 and row["reused"] + row["fresh"] <= 2048)


def call(text: str, cache: bool) -> Row:
    grammar = "root ::= " + " | ".join(json.dumps(c) for c in CODES)
    try:
        result = rpc("/completion", dict(prompt=text, temperature=0, seed=42, grammar=grammar,
                                         cache_prompt=cache, n_predict=16, stream=False))
        timing = result["timings"]
        row = dict(code=result["content"], reused=timing["cache_n"], fresh=timing["prompt_n"])
        if (valid(row) and row["code"] is not None and not result.get("truncated")
                and result.get("stop_type") != "limit" and 1 <= result["tokens_predicted"] <= 16
                and result["tokens_evaluated"] == row["reused"] + row["fresh"]):
            return row
    except (HTTPException, OSError, RuntimeError, KeyError, TypeError, ValueError):
        pass
    return dict(code=None, reused=None, fresh=None)


def metadata(model: str, requests: list[tuple[Row, str]], data: bytes) -> Row:
    return dict(manifest(model, [text for _, text in requests], data),
                protocol="repeatability-v1", cache_prompt="per row", starts=8)


def collect(model: str, directory: Path, executable: Path, weights: Path) -> None:
    requests = design()
    directory.mkdir(parents=True, exist_ok=False)
    path = directory / "records.jsonl"
    with path.open("xb") as stream:
        for idx in range(0, len(requests), 16):
            with server(executable.resolve(), weights.resolve(), MODELS[model][2]) as version:
                if version.splitlines()[0] != BUILD:
                    raise ValueError("Unexpected runtime")
                for meta, text in requests[idx:idx+16]:
                    result = call(text, meta["cache"])
                    stream.write((json.dumps(dict(meta, result=result)) + "\n").encode())
            stream.flush()
    meta = metadata(model, requests, path.read_bytes())
    (directory / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")


def replay(model: str, directory: Path) -> Row:
    requests = design()
    data = (directory / "records.jsonl").read_bytes()
    if json.loads((directory / "manifest.json").read_text()) != metadata(model, requests, data):
        raise ValueError("Unexpected manifest")
    results = []
    for (meta, _), line in zip(requests, data.splitlines(), strict=True):
        row = json.loads(line)
        result = row.pop("result")
        if json.dumps(row, sort_keys=True) != json.dumps(meta, sort_keys=True) or not valid(result):
            raise ValueError("Invalid or misaligned record")
        results.append(result)
    return summarize(results)


def summarize(results: list[Row]) -> Row:
    metrics: dict[str, Counter[str]] = {}
    targets: dict[tuple[object, ...], str | None] = {}
    reused: Counter[str] = Counter()
    prior_ok = False
    for (meta, _), row in zip(design(), results, strict=True):
        if meta["role"] == "prior":
            prior_ok = row["code"] is not None
            continue
        key: tuple[object, ...] = (meta["start"], meta["cache"], meta["arm"], meta["lap"], meta["index"])
        targets[key] = row["code"] if prior_ok else None
        if row["code"] is not None:
            reused[f'{meta["cache"]}/{meta["arm"]}/{row["reused"]}'] += 1
    for key, answer in targets.items():
        start, cache, arm, lap, index = key
        for axis, label, first, second in (
            (0, f"restart/{cache}", 0, 1), (1, f"cache/{arm}", False, True),
            (2, f"order/{cache}", ARMS[0], ARMS[1]), (3, f"within/{cache}", 0, 1)):
            if key[axis] != first:
                continue
            other = targets[(*key[:axis], second, *key[axis+1:])]
            metric = metrics.setdefault(label, Counter(pairs=0, incomplete=0, changed=0))
            metric["pairs"] += 1
            if None in (answer, other):
                metric["incomplete"] += 1
            elif answer != other:
                metric["changed"] += 1
    return dict(calls=len(results), failures=sum(r["code"] is None for r in results),
                comparisons=metrics, targetReuseHistogram=reused,
                codes={str(i): "".join(c or "-" for k, c in targets.items() if k[-1] == i)
                       for i in TARGETS})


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
