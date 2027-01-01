"""Offline overlap screen. Read a task manifest on stdin and print counts only."""
import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from itertools import combinations, product
from pathlib import Path


@dataclass(frozen=True)
class Task:
    family: str
    task: str
    template: str
    updates: tuple[str, ...]


def normalize(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError
    text = unicodedata.normalize("NFKC", value).casefold()
    result = " ".join(re.findall(r"[^\W_]+", text))
    if not result:
        raise ValueError
    return result


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError
    return row


def parse(raw: str) -> list[Task]:
    return tasks(json.loads(raw, object_pairs_hook=unique))


def tasks(rows: object) -> list[Task]:
    if not isinstance(rows, list) or not rows:
        raise ValueError
    result = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"family", "task", "template", "updates"}:
            raise ValueError
        updates = row["updates"]
        if not isinstance(updates, list) or not updates:
            raise ValueError
        result.append(Task(normalize(row["family"]), normalize(row["task"]),
                           normalize(row["template"]), tuple(normalize(x) for x in updates)))
    return result


def development() -> list[Task]:
    rows = []
    pilot = json.loads(Path("pilot/dev.json").read_text(encoding="utf-8"))
    rights = json.loads(Path("rights/cases.json").read_text(encoding="utf-8"))
    if pilot["version"] != "dev1" or rights["version"] != "rights-dev1":
        raise ValueError
    for case in pilot["cases"]:
        rows.append(dict(family="dev1", task=case["name"], template="dev1",
                         updates=[case["keep"], case["revise"]]))
    for group in rights["families"]:
        for case in group["cases"]:
            rows.append(dict(family=group["family"], task=case["id"], template=group["family"],
                             updates=[case["keep"], case["revise"]]))
    lookup = json.loads(Path("rights/lookup/cases.json").read_text(encoding="utf-8"))
    if (len(rows) != 12 or lookup["version"] != "lookup-dev1" or lookup["split"] != "development"
            or len(lookup["contexts"]) != 3 or set(lookup["updates"]) != {"withdraw", "undecided"}):
        raise ValueError
    for case in lookup["contexts"]:
        rows.append(dict(family="lookup-dev1", task=case["name"], template="lookup-dev1",
                         updates=list(lookup["updates"].values())))
    dispatch = json.loads(Path("dispatch/cases.json").read_text(encoding="utf-8"))
    if dispatch["version"] != "dispatch-dev1" or dispatch["split"] != "development":
        raise ValueError
    rows.append(dict(family="dispatch-dev1", task="parcel-route", template="dispatch-dev1",
                     updates=[dispatch["keep"], dispatch["revise"]]))
    return parse(json.dumps(rows))


def mask(text: str) -> str:
    return re.sub(r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d+)\b",
                  lambda x: "<id>" if x[0].isdigit() else "<day>", text)


def similar(a: str, b: str) -> bool:
    left, right = set(a.split()), set(b.split())
    return min(len(left), len(right)) >= 5 and 5 * len(left & right) >= 4 * len(left | right)


def shared_text(left: Task, right: Task) -> bool:
    return any(mask(x) == mask(y) or similar(mask(x), mask(y))
               for x in left.updates for y in right.updates)


def screen(rows: list[Task]) -> dict[str, int]:
    public = development()
    counts: Counter[str] = Counter(flagged_tasks=0, duplicate_task_pairs=0,
        cross_family_template_pairs=0, cross_family_text_pairs=0, public_family=0,
        public_task=0, public_template=0, public_exact=0, public_masked=0, public_similar=0)
    for row in rows:
        flags: set[str] = set()
        for other in public:
            for field in ("family", "task", "template"):
                if getattr(row, field) == getattr(other, field):
                    flags.add(field)
            for a in row.updates:
                for b in other.updates:
                    if a == b:
                        flags.add("exact")
                    elif mask(a) == mask(b):
                        flags.add("masked")
                    elif similar(mask(a), mask(b)):
                        flags.add("similar")
        counts.update("public_" + flag for flag in flags)
        counts["flagged_tasks"] += int(bool(flags))
    for left, right in combinations(rows, 2):
        counts["duplicate_task_pairs"] += int(left.task == right.task)
        if left.family != right.family:
            counts["cross_family_template_pairs"] += int(left.template == right.template)
            counts["cross_family_text_pairs"] += int(shared_text(left, right))
    return dict(counts)


def partitions(raw: str) -> tuple[dict[str, object], bool]:
    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {"calibration", "held-out"}:
        raise ValueError
    calibration, held = tasks(data["calibration"]), tasks(data["held-out"])
    report: dict[str, object] = {"semanticReviewRequired": True}
    flagged = False
    for name, rows in (("calibration", calibration), ("held-out", held)):
        flags = screen(rows)
        report[name] = dict(tasks=len(rows), families=len({r.family for r in rows}), flags=flags)
        flagged |= any(flags.values())
    cross: Counter[str] = Counter(family=0, task=0, template=0, text=0, flagged_pairs=0)
    for a, b in product(calibration, held):
        matches = dict(family=a.family == b.family, task=a.task == b.task,
                       template=a.template == b.template, text=shared_text(a, b))
        cross.update(k for k, match in matches.items() if match)
        cross["flagged_pairs"] += int(any(matches.values()))
    report["cross_split"] = dict(cross)
    return report, flagged or bool(cross["flagged_pairs"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partitions", action="store_true",
                        help="Screen calibration and held-out manifests together")
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read().decode("utf-8")
        if args.partitions:
            report, flagged = partitions(raw)
            print(json.dumps(report, sort_keys=True))
            return int(flagged)
        rows = parse(raw)
        flags = screen(rows)
    except (ValueError, TypeError, KeyError, OSError, RecursionError):
        print("Invalid manifest or unavailable reference data.", file=sys.stderr)
        return 2
    print(json.dumps(dict(tasks=len(rows), families=len({r.family for r in rows}), flags=flags,
                          semanticReviewRequired=True), sort_keys=True))
    return int(any(flags.values()))


if __name__ == "__main__":
    raise SystemExit(main())
