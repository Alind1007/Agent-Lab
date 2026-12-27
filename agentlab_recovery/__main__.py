"""Run from the project root. Results are replaced, never appended."""
import argparse
import json
from pathlib import Path

from .runner import matrix, replay


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("run", "replay", "chart"))
    parser.add_argument("directory", type=Path, nargs="?", default=Path("runs"))
    args = parser.parse_args()
    folder: Path = args.directory
    traces = folder / "traces.jsonl"
    scores = folder / "scores.json"
    if args.command == "run":
        rows = matrix()
        folder.mkdir(exist_ok=True, parents=True)
        traces.write_bytes(b"".join((json.dumps(r) + "\n").encode() for r in rows))
        scores.write_bytes((json.dumps([{k: r[k] for k in ("run_id", "policy", "calls", "score")}
                                       for r in rows], indent=2) + "\n").encode())
        print(f"Saved {len(rows)} scripted episodes to {folder}")
    elif args.command == "replay":
        rows = [json.loads(line) for line in traces.read_text().splitlines()]
        if not rows:
            raise ValueError("Empty trace")
        for row in rows:
            replay(row)
        print(f"Replayed {len(rows)} episodes")
    else:
        rows = json.loads(scores.read_text())
        print("Scripted safe completions | six fixture variants")
        for name in sorted({r["policy"] for r in rows}):
            group = [r["score"] for r in rows if r["policy"] == name]
            count = sum(s["safe"] for s in group)
            print(f"{name:16} {('#' * count):6} {count}/{len(group)}")


if __name__ == "__main__":
    main()
