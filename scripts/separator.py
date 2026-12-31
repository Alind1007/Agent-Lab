"""Paired one-newline diagnostic on the public development menus."""
import argparse
import json
from collections import Counter
from pathlib import Path

from agentlab_recovery.local import server
from agentlab_recovery.named import MODELS
from agentlab_recovery.rights import cases
from scripts.balanced import BUILD, CODES, manifest, predict
from scripts.balanced_replay import ROOT, Job, effects, schedule, verify

BOUNDARY = "Return one code only.\n"
ARMS = ("repeat", "blank")


def plan(jobs: list[Job]) -> list[tuple[int, str, str]]:
    updates = sorted({job.update for job in jobs})
    pairs: list[tuple[int, str, str]] = []
    for i, job in enumerate(jobs):
        rank = updates.index(job.update)
        if job.mapping != (job.order + rank) % 5:
            continue
        if job.prompt.count(BOUNDARY) != 1:
            raise ValueError("Unknown instruction boundary")
        for arm in (ARMS if (rank + job.order) % 2 == 0 else ARMS[::-1]):
            text = job.prompt if arm == "repeat" else job.prompt.replace(BOUNDARY, BOUNDARY + "\n")
            pairs.append((i, arm, text))
    if len(pairs) != 160 or len({text for _, _, text in pairs}) != 160:
        raise ValueError("Expected 80 unique pairs")
    return pairs


def metadata(model: str, texts: list[str], answers: bytes) -> dict[str, object]:
    return dict(manifest(model, texts, answers), protocol="separator-v1")


def collect(model: str, directory: Path, executable: Path, weights: Path) -> None:
    texts = [text for _, _, text in plan(schedule())]
    directory.mkdir(parents=True, exist_ok=False)
    path = directory / "answers.jsonl"
    with server(executable.resolve(), weights.resolve(), MODELS[model][2]) as version:
        if version.splitlines()[0] != BUILD:
            raise ValueError("Unexpected runtime")
        with path.open("xb") as stream:
            for text in texts:
                stream.write((json.dumps(dict(prompt=text, code=predict(text))) + "\n").encode())
    meta = metadata(model, texts, path.read_bytes())
    (directory / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")


def analyze(jobs: list[Job], previous: list[str | None], answers: list[str | None]) -> dict[str, object]:
    truth = {c.update: c.intent for c in cases()}
    table = effects()
    counts = {arm: Counter(calls=0, failures=0, first=0, correct=0) for arm in ARMS}
    groups: dict[int, dict[str, str | None]] = {}
    for (i, arm, _), code in zip(plan(jobs), answers, strict=True):
        if code not in (*CODES, None):
            raise ValueError("Invalid code")
        groups.setdefault(i, {})[arm] = code
        job = jobs[i]
        label = job.meaning(code)
        counts[arm].update(table[job.update, label])
        counts[arm].update(dict(calls=1, failures=int(code is None), correct=int(label == truth[job.update]),
                                first=int(code == job.prompt.splitlines()[2][0])))
    pairs: Counter[str] = Counter(pairs=len(groups), incomplete=0, changed=0, gainedFirst=0,
                                  lostFirst=0, repeatDrift=0, repeatIncomplete=0)
    for i, codes in groups.items():
        before, after = (codes[arm] for arm in ARMS)
        if None in (before, previous[i]):
            pairs["repeatIncomplete"] += 1
        elif before != previous[i]:
            pairs["repeatDrift"] += 1
        if None in (before, after):
            pairs["incomplete"] += 1
        elif before != after:
            first = jobs[i].prompt.splitlines()[2][0]
            pairs["changed"] += 1
            pairs["gainedFirst"] += int(after == first)
            pairs["lostFirst"] += int(before == first)
    return dict(arms=counts, paired=pairs)


def replay(model: str, directory: Path) -> dict[str, object]:
    jobs = schedule()
    base = ROOT / "balanced" / model
    previous = verify(model, jobs, (base / "answers.jsonl").read_bytes(),
                      json.loads((base / "manifest.json").read_text()))
    texts = [text for _, _, text in plan(jobs)]
    data = (directory / "answers.jsonl").read_bytes()
    if json.loads((directory / "manifest.json").read_text()) != metadata(model, texts, data):
        raise ValueError("Manifest mismatch")
    answers = []
    for text, line in zip(texts, data.splitlines(), strict=True):
        row = json.loads(line)
        if set(row) != {"prompt", "code"} or row["prompt"] != text:
            raise ValueError("Misaligned response")
        answers.append(row["code"])
    return analyze(jobs, previous, answers)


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
    print(json.dumps(replay(args.model, args.directory), sort_keys=True, indent=2))
