"""Fresh constrained-menu collection against the previously recorded read arm."""
import argparse
import json
import re
import subprocess
from dataclasses import asdict
from pathlib import Path

from .local import server
from .named import MODELS, decode
from .rights_eval import Episode, Row, canonical, evaluate, replay, schedule, settings
from .rights_guard import constrained
from .rights_pairs import contrast
from .rights_read import ROOT, verify as baseline

FOLDER = Path("rights/guard")


def config(model: str) -> Row:
    return dict(settings(model), experiment="rights-write-mask-v1", initial_list=True)


def collect(path: Path, model: str, executable: Path, weights: Path) -> None:
    if path.exists():
        raise FileExistsError(path)
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    meta = config(model)
    path.parent.mkdir(parents=True, exist_ok=True)
    with server(executable, weights, MODELS[model][2]) as runtime, path.open("x") as stream:
        print(canonical(dict(settings=meta, runtime=runtime, source=source)), file=stream, flush=True)
        for case in schedule():
            episode = evaluate(case, decode, initial_list=True, renderer=constrained)
            print(canonical(asdict(episode)), file=stream, flush=True)


def verify(path: Path, model: str) -> dict[str, Episode]:
    header, *rows = map(json.loads, path.read_text().splitlines())
    if (canonical(header["settings"]) != canonical(config(model))
            or not re.fullmatch("[0-9a-f]{40}", header["source"])
            or not isinstance(header["runtime"], str) or not header["runtime"].strip()):
        raise ValueError("Invalid constrained run metadata")
    return {c.key: replay(c, row, initial_list=True, renderer=constrained)
            for c, row in zip(schedule(), rows, strict=True)}


def report(path: Path, model: str) -> Row:
    control = baseline(ROOT / f"{model}.jsonl", model)["read"]
    masked = verify(path, model)
    result: Row = {}
    for group in ("all", "keep", "revise", "timeout"):
        keys = [k for k in control if group == "all" or group == k.split("/")[1]
                or (group == "timeout" and not k.endswith("/clean"))]
        row = contrast(dict(repeat=control, read=masked), control, keys, repeat_forced=True)
        result[group] = dict(control=row["repeat"], masked=row["read"],
                             transitions=row["transitions"], incomplete_pairs=row["incomplete_pairs"])
    return result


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
