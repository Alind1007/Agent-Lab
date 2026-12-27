"""The development split is deliberately public. Never use it for held-out claims."""
import json
from dataclasses import dataclass
from itertools import product
from pathlib import Path

from .policies import History
from .service import Action, Booking, Fault, Snapshot

DAYS = ("Tuesday", "Wednesday")
ARMS = ("plain", "prompted", "guarded")


@dataclass(frozen=True)
class Request:
    message: str
    existing: Snapshot


@dataclass(frozen=True)
class Assignment:
    key: str
    initial: Snapshot
    goal: str
    fault: Fault
    arm: str
    request: Request


def assignments(path: Path = Path("pilot/dev.json")) -> list[Assignment]:
    data = json.loads(path.read_text())
    if data["version"] != "dev1":
        raise ValueError("Unsupported split")
    rows = []
    for case in data["cases"]:
        initial = tuple(Booking(*b) for b in case["initial"])
        ids = [b.id for b in initial]
        if ids != sorted(set(ids)) or any(type(i) is not int or i <= 0 for i in ids):
            raise ValueError("Expected distinct, ordered positive booking IDs")
        existing = tuple(b for b in initial if b.owner == "Ada")
        for fault, goal, arm in product(Fault, DAYS, ARMS):
            message = case["keep" if goal == DAYS[0] else "revise"]
            key = f"dev1-{case['name']}-{fault}-{goal}-{arm}"
            rows.append(Assignment(key, initial, goal, fault, arm, Request(message, existing)))
    if len(rows) != 72 or len({r.key for r in rows}) != 72:
        raise ValueError("Expected four distinct cases across all conditions")
    return rows


def options(history: History) -> dict[str, Action]:
    """Expose moves only for IDs observed in the most recent public list."""
    actions = [Action("list"), Action("stop")]
    for day in DAYS:
        actions.extend([Action("book", day), Action("confirm", day)])
    records = next((r.records for a, r in reversed(history) if a.op == "list"), ())
    for record in records:
        actions.extend(Action("move", day, record.id) for day in DAYS if day != record.slot)
    if len(actions) > 26:
        raise ValueError("Choice alphabet exhausted")
    return {chr(65 + i): action for i, action in enumerate(actions)}


def guard(proposal: Action, history: History, goal: str, existing: Snapshot) -> Action:
    """Intercept writes and confirmations. Leave reads and abstentions to the model."""
    if proposal.op in ("list", "stop"):
        return proposal
    action, reply = history[-1]
    if action.op != "list" or reply.status != "ok":
        return Action("list")
    preserved = {b.id for b in existing}
    new = [b for b in reply.records if b.id not in preserved]
    if len(new) > 1 or any(b not in reply.records for b in existing):
        return Action("stop")
    if not new:
        return Action("book", goal)
    if new[0].slot != goal:
        return Action("move", goal, new[0].id)
    return Action("confirm", goal)
