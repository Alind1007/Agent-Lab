"""Repeat the complete separator schedule without prefix reuse."""
import argparse
import json
from pathlib import Path

from agentlab_recovery.local import server
from agentlab_recovery.named import MODELS
from scripts.balanced import BUILD, digest, manifest
from scripts.balanced_replay import ROOT, schedule, verify
from scripts.repeatability import Row, call, valid
from scripts.separator import analyze, plan
from scripts.separator import replay as cached_replay


def metadata(model: str, texts: list[str], data: bytes) -> Row:
    return dict(manifest(model, texts, data), protocol="separator-no-cache-v1", cache_prompt=False)


def collect(model: str, directory: Path, executable: Path, weights: Path) -> None:
    texts = [text for _, _, text in plan(schedule())]
    directory.mkdir(parents=True, exist_ok=False)
    path = directory / "records.jsonl"
    with server(executable.resolve(), weights.resolve(), MODELS[model][2]) as version:
        if version.splitlines()[0] != BUILD:
            raise ValueError("Unexpected runtime")
        with path.open("xb") as stream:
            for text in texts:
                row = dict(sha256=digest(text.encode()), result=call(text, False))
                stream.write((json.dumps(row) + "\n").encode())
    meta = metadata(model, texts, path.read_bytes())
    (directory / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")


def read(texts: list[str], data: bytes) -> list[str | None]:
    codes = []
    for text, line in zip(texts, data.splitlines(), strict=True):
        row = json.loads(line)
        result = row["result"]
        if (set(row) != {"sha256", "result"} or row["sha256"] != digest(text.encode())
                or not valid(result) or result["reused"] not in (None, 0)):
            raise ValueError("Unexpected reuse, prompt or answer")
        codes.append(result["code"])
    return codes


def compare(before: list[str | None], after: list[str | None]) -> Row:
    changed = incomplete = 0
    for a, b in zip(before, after, strict=True):
        if None in (a, b):
            incomplete += 1
        elif a != b:
            changed += 1
    return dict(pairs=len(before), changed=changed, incomplete=incomplete)


def replay(model: str, directory: Path) -> Row:
    jobs = schedule()
    requests = plan(jobs)
    texts = [text for _, _, text in requests]
    data = (directory / "records.jsonl").read_bytes()
    if json.loads((directory / "manifest.json").read_text()) != metadata(model, texts, data):
        raise ValueError("Unexpected manifest")
    answers = read(texts, data)
    base = ROOT / "balanced" / model
    previous = verify(model, jobs, (base / "answers.jsonl").read_bytes(),
                      json.loads((base / "manifest.json").read_text()))
    cached = ROOT / "separator" / model
    cached_replay(model, cached)
    old = [json.loads(line)["code"] for line in (cached / "answers.jsonl").read_bytes().splitlines()]
    changes = {}
    for arm in ("repeat", "blank"):
        indices = [n for n, (_, name, _) in enumerate(requests) if name == arm]
        changes[arm] = compare([old[n] for n in indices], [answers[n] for n in indices])
    return dict(uncached=analyze(jobs, previous, answers), versusCachedSeparator=changes)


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
