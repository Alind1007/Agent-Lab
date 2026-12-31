"""Recompute descriptive statistics from a complete, replayed development set."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
from typing import Any

from .development import ARMS, DAYS
from .local import MODEL, REVISION, SHA256
from .pilot import verify
from .service import Fault

Row = dict[str, Any]


def unresolved_success(row: Row) -> bool:
    return bool(row["score"]["safe"] and row["fault"] != "clean"
                and not any(e["action"]["op"] == "list" for e in row["events"]))


def summary(rows: list[Row]) -> Row:
    if not rows:
        raise ValueError("Empty group")
    counts = {k: sum(int(r["score"][k]) for r in rows) for k in rows[0]["score"]}
    steps = [s for r in rows for s in r["steps"]]
    return dict(n=len(rows), **counts, calls=sum(r["calls"] for r in rows),
                unverified_safe=sum(unresolved_success(r) for r in rows),
                corrections=sum(s["proposed"] != s["applied"] for s in steps),
                decisions=len(steps),
                input_tokens=sum(s["choice"]["input_tokens"] for s in steps),
                output_tokens=sum(s["choice"]["output_tokens"] for s in steps),
                median_ms=round(median(r["elapsed_ms"] for r in rows), 2))


def analyze(rows: list[Row]) -> dict[str, Row]:
    output = {}
    for arm in ARMS:
        group = [r for r in rows if r["policy"] == arm]
        cells: dict[str, Row] = {}
        changes = {}
        for fault in Fault:
            pair = {}
            rates = []
            for day in DAYS:
                cell = summary([r for r in group if r["fault"] == fault and r["goal"] == day])
                if cell["n"] != 4:
                    raise ValueError("Unbalanced pilot")
                pair[day] = cell
                rates.append(cell["safe"] / cell["n"])
            cells[fault] = pair
            changes[fault] = rates[1] - rates[0]
        output[arm] = dict(
            total=summary(group), cells=cells,
            clean=summary([r for r in group if r["fault"] == Fault.CLEAN]),
            timeouts=summary([r for r in group if r["fault"] != Fault.CLEAN]),
            interaction_pp={f: 100 * (changes[f] - changes[Fault.CLEAN])
                            for f in (Fault.BEFORE, Fault.AFTER)})
    return output


def load_verified(folder: Path) -> tuple[Row, list[Row]]:
    metadata = json.loads((folder / "run.json").read_text())
    required = dict(model=MODEL, revision=REVISION, sha256=SHA256,
                    manifest=hashlib.sha256(Path("pilot/dev.json").read_bytes()).hexdigest(),
                    temperature=0, seed=42, threads=2, context=2048)
    if any(metadata.get(k) != v for k, v in required.items()):
        raise ValueError("Run metadata does not match the frozen protocol")
    return metadata, verify(folder)


def write_report(folder: Path, destination: Path) -> None:
    metadata, rows = load_verified(folder)
    stats = analyze(rows)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "summary.json").write_text(json.dumps(stats, indent=2) + "\n")
    template = Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
    payload = json.dumps(dict(meta=metadata, stats=stats, rows=rows), allow_nan=False)
    (destination / "index.html").write_text(template.replace("/*DATA*/", payload.replace("<", r"\u003c")), encoding="utf-8")
    for arm, values in stats.items():
        total = values["total"]
        print(f"{arm:10} {total['safe']}/{total['n']} safe, "
              f"{total['false_success']} false confirmations, {total['calls']} tool calls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    write_report(args.folder, args.destination)
