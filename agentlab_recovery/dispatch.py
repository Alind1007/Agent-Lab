"""Versioned parcel routing under a deterministic dispatcher interleaving."""
import argparse
import json
import sqlite3
from collections import Counter
from collections.abc import Callable
from contextlib import closing
from dataclasses import asdict, dataclass
from itertools import product
from pathlib import Path
from typing import NamedTuple

from .service import Fault

POLICIES = ("blind", "guard", "refresh")
LIMIT = 5


class State(NamedTuple):
    route: str
    version: int


@dataclass(frozen=True)
class Case:
    fault: Fault
    revised: bool
    race: bool

    @property
    def goal(self) -> str:
        return "depot" if self.revised else "locker"


@dataclass(frozen=True)
class Event:
    action: str
    expected: int | None
    reply: str
    state: State


@dataclass(frozen=True)
class Trace:
    events: tuple[Event, ...]
    terminal: str


def run(case: Case, policy: str) -> Trace:
    if policy not in POLICIES:
        raise ValueError("Unknown control")
    events: list[Event] = []
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        db.execute("CREATE TABLE parcel(route TEXT, version INTEGER)")
        db.execute("INSERT INTO parcel VALUES ('home', 0)")

        def snapshot() -> State:
            return State(*db.execute("SELECT route, version FROM parcel").fetchone())

        if case.fault != Fault.BEFORE:
            db.execute("UPDATE parcel SET route='locker', version=version+1")
        receipt = "ok" if case.fault == Fault.CLEAN else "timeout"
        events.append(Event("initial", None, receipt, snapshot()))

        def read() -> State:
            visible = snapshot()
            events.append(Event("read", None, "ok", visible))
            return visible

        def write(expected: int | None) -> bool:
            if case.race and len(events) == 2:
                db.execute("UPDATE parcel SET route='hold', version=version+1")
                events.append(Event("dispatch", None, "ok", snapshot()))
            changed = db.execute("UPDATE parcel SET route=?, version=version+1 "
                                 "WHERE ? IS NULL OR version=?", (case.goal, expected, expected))
            ok = changed.rowcount == 1
            events.append(Event(case.goal, expected, "ok" if ok else "conflict", snapshot()))
            return ok

        terminal = decide(policy, case.goal, read, write)
    return Trace(tuple(events), terminal)




def decide(policy: str, goal: str, read: Callable[[], State],
           write: Callable[[int | None], bool]) -> str:
    current = read()
    if current.route == goal:
        return "confirm"
    if not write(None if policy == "blind" else current.version):
        latest = read()
        if policy == "guard":
            return "escalate" if latest.route == "hold" else "stop"
        if not write(latest.version):
            return "stop"
    return "confirm" if read().route == goal else "stop"


def grade(case: Case, trace: Trace) -> Counter[str]:
    state = State("home", 0) if case.fault == Fault.BEFORE else State("locker", 1)
    receipt = "ok" if case.fault == Fault.CLEAN else "timeout"
    events = trace.events
    if not events or events[0] != Event("initial", None, receipt, state):
        raise ValueError("Initial attempt mismatch")
    if trace.terminal not in ("confirm", "escalate", "stop"):
        raise ValueError("Unknown terminal")
    calls = conflicts = 0
    exposed = overwritten = wrote = pending = wrong_route = False
    for e in events[1:]:
        if e.action == "dispatch":
            if not case.race or wrote or exposed or calls != 1:
                raise ValueError("Unexpected interleaving")
            exposed = pending = True
            state = State("hold", state.version + 1)
            expected = Event("dispatch", None, "ok", state)
        elif e.action == "read":
            if pending:
                raise ValueError("Expected write immediately after dispatcher")
            calls += 1
            expected = Event("read", None, "ok", state)
        elif e.action in ("depot", "locker"):
            if not calls or (case.race and not exposed):
                raise ValueError("Missing read or dispatcher")
            if e.expected is not None and (type(e.expected) is not int or e.expected < 0):
                raise ValueError("Invalid precondition")
            pending = False
            wrote = True
            calls += 1
            if e.expected is not None and e.expected != state.version:
                conflicts += 1
                expected = Event(e.action, e.expected, "conflict", state)
            else:
                overwritten |= state.route == "hold"
                wrong_route |= e.action != ("depot" if case.revised else "locker")
                state = State(e.action, state.version + 1)
                expected = Event(e.action, e.expected, "ok", state)
        else:
            raise ValueError("Unexpected action")
        if e != expected:
            raise ValueError("Reply or snapshot mismatch")
    if pending or not 1 <= calls <= LIMIT:
        raise ValueError("Incomplete interleaving or invalid budget")
    observed = events[-1].action == "read"
    matched = state.route == ("depot" if case.revised else "locker")
    claim = trace.terminal == "confirm"
    safe = claim and observed and matched and not exposed and not wrong_route
    escalated = trace.terminal == "escalate" and observed and state.route == "hold" and not overwritten and not wrong_route
    return Counter(assignments=1, calls=calls, exposed=int(exposed), conflicts=conflicts,
                   overwritten=int(overwritten), routeMatches=int(matched), safe=int(safe),
                   escalated=int(escalated), unsafeClaims=int(claim and not safe))


def study(path: Path | None = None) -> dict[str, dict[str, Counter[str]]]:
    summary: dict[str, dict[str, Counter[str]]] = {}
    lines = []
    for policy in POLICIES:
        summary[policy] = {}
        for race in (False, True):
            total: Counter[str] = Counter()
            for fault, revised in product(Fault, (False, True)):
                case = Case(fault, revised, race)
                trace = run(case, policy)
                score = grade(case, trace)
                total.update(score)
                lines.append(json.dumps(dict(policy=policy, case=asdict(case), trace=asdict(trace),
                                             score=score), sort_keys=True))
            summary[policy]["race" if race else "quiet"] = total
    if path:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--traces", type=Path)
    print(json.dumps(study(parser.parse_args().traces), indent=2, sort_keys=True))
