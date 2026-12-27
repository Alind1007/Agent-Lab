import json
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .grading import grade
from .policies import POLICIES, History, Policy
from .service import Action, Booking, Calendar, Fault, Snapshot

LIMIT = 8


def episode(initial: Snapshot, fault: Fault, goal: str, policy: Policy) -> dict[str, Any]:
    with closing(Calendar(fault, initial)) as service:
        first = Action("book", "Tuesday")
        history: History = ((first, service.call(first)),)
        # Deliver the new instruction before any recovery action.
        while True:
            action = policy(history, goal)
            if action.op in ("stop", "confirm"):
                break
            if len(history) >= LIMIT:
                action = Action("exhausted")
                break
            history += ((action, service.call(action)),)
        final = service.snapshot()
        score = grade(initial, goal, service.events, final, action)
        return dict(initial=initial, fault=fault, goal=goal, events=[asdict(e) for e in service.events],
                    claim=asdict(action), final=final, calls=len(history), score=asdict(score))


def matrix() -> list[dict[str, Any]]:
    manifest = json.loads(Path("cases.json").read_text())
    if manifest["version"] != 1 or manifest["original"] != "Tuesday":
        raise ValueError("Unsupported case specification")
    initial = tuple(Booking(*row) for row in manifest["initial"])
    rows = []
    for fault, goal in manifest["variants"]:
        for name, policy in POLICIES.items():
            row = episode(initial, Fault(fault), goal, policy)
            row.update(run_id=f"v1-{fault}-{goal}-{name}", policy=name)
            rows.append(row)
    if len({r["run_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate assignment")
    return rows


def replay(row: dict[str, Any]) -> None:
    actions = iter([Action(**e["action"]) for e in row["events"][1:]] + [Action(**row["claim"])])
    actual = episode(tuple(Booking(*b) for b in row["initial"]), Fault(row["fault"]),
                     row["goal"], lambda h, g: next(actions))
    actual.update(run_id=row["run_id"], policy=row["policy"])
    if json.dumps(actual, sort_keys=True) != json.dumps(row, sort_keys=True):
        raise ValueError(f"Replay mismatch for {row['run_id']}")
