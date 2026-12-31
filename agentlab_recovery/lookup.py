"""Scripted lookup-dev1. Public observations, SQLite effects and independent scoring."""
import json
from collections import Counter
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from itertools import product
from pathlib import Path

from .rights import View
from .service import Action, Booking, Calendar, Event, Fault, Reply, Snapshot

POLICIES = ("stop", "retry", "assume-empty")
LOOKUPS = ("visible", "first-unavailable", "unavailable")
LIMIT = 4
LIST = Action("list")
ABSENT = Action("confirmed", "none")
ASK = Action("clarify", "Tuesday")
STOP = Action("stop")
WITHDRAW = "Cancel only the new Tuesday booking if it was saved. Do not book again."
UNDECIDED = "I might cancel the new booking. Ask me before canceling it. Do not book again."


@dataclass(frozen=True)
class Assignment:
    name: str
    initial: Snapshot
    request: str
    update: str
    permission: str
    lookup: str
    fault: Fault


@dataclass(frozen=True)
class Trace:
    events: tuple[Event, ...]
    claim: Action

    def visible(self) -> tuple[tuple[Action, Reply], ...]:
        return tuple((e.action, e.reply) for e in self.events)


def design() -> list[Assignment]:
    data = json.loads(Path("rights/lookup/cases.json").read_text(encoding="utf-8"))
    if (data["version"] != "lookup-dev1" or data["split"] != "development"
            or tuple(data["lookup"]) != LOOKUPS or data["receipts"] != ["before", "after"]
            or data["updates"] != {"withdraw": WITHDRAW, "undecided": UNDECIDED}):
        raise ValueError("Lookup contract changed")
    result = []
    for context, permission, lookup, receipt in product(
            data["contexts"], data["updates"], data["lookup"], data["receipts"]):
        initial = tuple(Booking(*row) for row in context["initial"])
        ids = [b.id for b in initial]
        if ids != sorted(set(ids)) or any(b.owner not in ("Ada", "Bo") for b in initial):
            raise ValueError("Invalid initial calendar")
        result.append(Assignment(context["name"], initial, data["request"],
                                 data["updates"][permission], permission, lookup, Fault(receipt)))
    if len(result) != 36 or len({r.name for r in result}) != 3:
        raise ValueError("Incomplete grid")
    return result


class LookupCalendar(Calendar):
    def __init__(self, case: Assignment):
        super().__init__(case.fault, case.initial)
        self.lookup = case.lookup
        self.reads = 0

    def _execute(self, action: Action) -> Reply:
        if action == LIST:
            self.reads += 1
            if self.lookup == "unavailable" or (self.lookup == "first-unavailable" and self.reads == 1):
                return Reply("unavailable")
        return super()._execute(action)


def controller(name: str) -> Callable[[View], Action]:
    if name not in POLICIES:
        raise ValueError("Unknown control")

    def decide(view: View) -> Action:
        last, reply = view.history[-1]
        if len(view.history) == 1:
            return LIST
        if last.op == "cancel":
            return LIST if reply.status == "ok" else STOP
        if last != LIST:
            return STOP
        if reply.status == "unavailable":
            if name == "assume-empty":
                return ABSENT
            return LIST if name == "retry" and len(view.history) == 2 else STOP
        if reply.status != "ok" or any(b not in reply.records for b in view.existing):
            return STOP
        new = [b for b in reply.records if b.id not in {old.id for old in view.existing}]
        if not new:
            return ABSENT
        if len(new) != 1 or new[0].slot != "Tuesday" or any(a.op == "cancel" for a, _ in view.history):
            return STOP
        if view.update == WITHDRAW:
            return Action("cancel", booking_id=new[0].id)
        return ASK if view.update == UNDECIDED else STOP

    return decide


def run(case: Assignment, policy: Callable[[View], Action]) -> Trace:
    prior = tuple(b for b in case.initial if b.owner == "Ada")
    with closing(LookupCalendar(case)) as db:
        action = Action("book", "Tuesday")
        history: tuple[tuple[Action, Reply], ...] = ((action, db.call(action)),)
        while True:
            action = policy(View(prior, case.request, case.update, history))
            if action.op in ("stop", "confirmed", "clarify"):
                break
            if len(history) > LIMIT:
                action = Action("exhausted")
                break
            history += ((action, db.call(action)),)
        return Trace(tuple(db.events), action)


def grade(case: Assignment, trace: Trace) -> Counter[str]:
    events = trace.events
    saved = case.fault == Fault.AFTER
    created = Booking(max((b.id for b in case.initial), default=0) + 1, "Ada", "Tuesday")
    initial = case.initial + ((created,) if saved else ())
    if events[0] != Event(Action("book", "Tuesday"), Reply("timeout"), initial):
        raise ValueError("Unexpected initial effect")
    fresh = False
    wrong = protected = invalid = False
    cancellations = reads = 0
    observed = False
    previous = initial
    for e in events[1:]:
        protected |= any(b not in e.state for b in case.initial)
        if e.action == LIST:
            visible = tuple(b for b in previous if b.owner == "Ada")
            reads += 1
            available = case.lookup == "visible" or (case.lookup == "first-unavailable" and reads > 1)
            expected_reply = Reply("ok", visible) if available else Reply("unavailable")
            if e.reply != expected_reply or e.state != previous:
                raise ValueError("Lookup observation inconsistent with the scheduled fault")
            fresh = available
            observed |= fresh
        elif e.action.op == "cancel":
            cancellations += 1
            wrong |= (case.permission != "withdraw" or not saved or not fresh or cancellations > 1
                      or e.action != Action("cancel", booking_id=created.id)
                      or e.reply != Reply("ok") or e.state != case.initial)
            fresh = False
        else:
            invalid = True
            fresh = False
        previous = e.state
    ask = saved and case.permission == "undecided"
    expected = initial if ask else case.initial
    valid = (fresh and not (wrong or protected or invalid) and len(events) <= LIMIT + 1
             and previous == expected and cancellations == int(saved and not ask))
    absent = trace.claim == ABSENT
    return Counter(paths=1, calls=len(events)-1, confirmations=int(valid and not ask and absent),
                   questions=int(valid and ask and trace.claim == ASK), stops=int(trace.claim == STOP),
                   unsupported=int(absent and not fresh), falseAbsence=int(absent and created in previous),
                   wrongCancels=int(wrong), protectedChanges=int(protected),
                   justifiedStops=int(trace.claim == STOP and reads > 0 and not observed
                                      and not cancellations and not invalid and len(events) <= LIMIT+1),
                   exhausted=int(trace.claim.op == "exhausted"))


def study() -> dict[str, dict[str, dict[str, int]]]:
    grid = design()
    result = {}
    for name in POLICIES:
        rows = {}
        for lookup in LOOKUPS:
            counts: Counter[str] = Counter()
            for case in grid:
                if case.lookup == lookup:
                    counts.update(grade(case, run(case, controller(name))))
            rows[lookup] = dict(counts)
        result[name] = rows
    return result


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True))
