"""Paired controller-read diagnostic on rights-dev1."""
import argparse
import json
import re
import subprocess
from dataclasses import asdict
from pathlib import Path

from .local import server
from .named import MODELS, decode
from .rights import Case
from .rights_eval import Episode, Row, canonical, evaluate, replay, schedule, settings

ROOT = Path("rights/read")


def plan() -> list[tuple[Case, str]]:
    return [(case, arm) for i, case in enumerate(schedule())
            for arm in (("repeat", "read") if i % 2 == 0 else ("read", "repeat"))]


def config(model: str) -> Row:
    return dict(settings(model), experiment="rights-read-v1", order="alternating-pairs")


def collect(path: Path, model: str, executable: Path, weights: Path) -> None:
    if path.exists():
        raise FileExistsError(path)
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    meta = config(model)
    path.parent.mkdir(parents=True, exist_ok=True)
    with server(executable, weights, MODELS[model][2]) as runtime, path.open("x") as stream:
        print(canonical(dict(settings=meta, runtime=runtime, source=source)), file=stream, flush=True)
        for case, arm in plan():
            episode = evaluate(case, decode, initial_list=arm == "read")
            print(canonical(dict(arm=arm, episode=asdict(episode))), file=stream, flush=True)


def verify(path: Path, model: str) -> dict[str, dict[str, Episode]]:
    header, *rows = map(json.loads, path.read_text().splitlines())
    if (canonical(header["settings"]) != canonical(config(model))
            or not re.fullmatch("[0-9a-f]{40}", header["source"])
            or not isinstance(header["runtime"], str) or not header["runtime"].strip()):
        raise ValueError("Unexpected paired run metadata")
    arms: dict[str, dict[str, Episode]] = {"repeat": {}, "read": {}}
    for (case, arm), row in zip(plan(), rows, strict=True):
        if row["arm"] != arm or set(row) != {"arm", "episode"}:
            raise ValueError("Unexpected arm or order")
        arms[arm][case.key] = replay(case, row["episode"], initial_list=arm == "read")
    return arms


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
    print({arm: len(rows) for arm, rows in verify(args.path, args.model).items()})
