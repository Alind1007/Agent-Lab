"""Audit overlap and remove one fixture family at a time from reply-filter results."""
import json
from collections import Counter

from agentlab_recovery.rights import cases
from scripts.balanced_replay import ROOT
from scripts.response_scope import measure
from scripts.response_stress import Exposure, paths


def family_map() -> dict[str, str]:
    # An unchanged Tuesday instruction still belongs to its task's revision family.
    mapping = {c.key.split("/")[0]: c.intent for c in cases() if c.intent != "keep"}
    if len(mapping) != 8 or sorted(Counter(mapping.values()).values()) != [2] * 4:
        raise ValueError("Expected four families of two tasks")
    return mapping


def coverage(rows: list[Exposure], families: dict[str, str]) -> dict[str, int]:
    tasks = [r.case.key.split("/")[0] for r in rows]
    return dict(paths=len(rows), assignments=len({r.case.key for r in rows}),
                updates=len({r.case.update for r in rows}), tasks=len(set(tasks)),
                families=len({families[task] for task in tasks}),
                keep=sum(r.case.intent == "keep" for r in rows))


def audit() -> dict[str, object]:
    families = family_map()
    reference = json.loads((ROOT / "response/scope/summary.json").read_text())
    union = []
    report = {}
    for name, rows in paths():
        union.extend(rows)
        total = measure(rows)
        if total != reference[name]:
            raise ValueError("Reply-filter results have drifted")
        omitted = {}
        for family in sorted(set(families.values())):
            subset = [row for row in rows if families[row.case.key.split("/")[0]] != family]
            counts = measure(subset)
            omitted[family] = dict(coverage(subset, families), lost=counts.get("lost", 0),
                                   prevented=counts.get("prevented", 0),
                                   wrongBefore=counts.get("wrongBefore", 0),
                                   wrongAfter=counts.get("wrongAfter", 0))
        report[name] = dict(full=coverage(rows, families), omit=omitted)
    return dict(conditions=report, combinedCoverage=coverage(union, families))


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
