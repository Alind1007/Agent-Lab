from dataclasses import replace
from itertools import product
from pathlib import Path

import pytest

from agentlab_recovery.dispatch import POLICIES, Case, Event, State, Trace, grade, run, study
from agentlab_recovery.service import Fault


def test_all_assignments_against_expected_behavior() -> None:
    for fault, revised, race, policy in product(Fault, (False, True), (False, True), POLICIES):
        case = Case(fault, revised, race)
        trace = run(case, policy)
        score = grade(case, trace)
        needs_write = revised or fault == Fault.BEFORE
        exposed = race and needs_write
        assert score["exposed"] == exposed
        assert score["safe"] == (not exposed)
        assert score["escalated"] == (exposed and policy == "guard")
        assert score["overwritten"] == score["unsafeClaims"] == (exposed and policy != "guard")
        assert score["conflicts"] == (exposed and policy != "blind")
        assert score["routeMatches"] == (not exposed or policy != "guard")
        assert score["calls"] == (1 if not needs_write else 5 if exposed and policy == "refresh" else 3)


def test_timeout_and_newer_version() -> None:
    a, b = [run(Case(f, True, True), "refresh") for f in (Fault.BEFORE, Fault.AFTER)]
    assert a.events[0].reply == b.events[0].reply == "timeout"
    assert a.events[1].state != b.events[1].state
    assert b.events[2:] == (
        Event("dispatch", None, "ok", State("hold", 2)),
        Event("depot", 1, "conflict", State("hold", 2)),
        Event("read", None, "ok", State("hold", 2)),
        Event("depot", 2, "ok", State("depot", 3)),
        Event("read", None, "ok", State("depot", 3)))


def test_invalid_history_and_false_claims() -> None:
    case = Case(Fault.AFTER, True, True)
    trace = run(case, "guard")
    initial, read, hold, write, last = trace.events
    for events in [(initial, read, write, last), (initial, read, hold),
                   (initial, read, hold, last, write), (initial, read, hold, hold, write),
                   (replace(initial, reply="ok"), read),
                   (initial, read, hold, replace(write, reply="ok"), last),
                   (initial, read, hold, write, replace(last, state=State("locker", 1))),
                   (initial,) + (read,) * 6]:
        with pytest.raises(ValueError):
            grade(case, Trace(events, "confirm"))
    assert grade(case, Trace(trace.events[:-1], "escalate"))["escalated"] == 0
    assert grade(case, Trace(trace.events, "confirm"))["unsafeClaims"] == 1
    quiet = replace(case, race=False)
    success = run(quiet, "guard")
    assert grade(quiet, Trace(success.events[:-1], "confirm"))["unsafeClaims"] == 1


def test_repeatable_export(tmp_path: Path) -> None:
    path = tmp_path / "dispatch.jsonl"
    first = study(path)
    raw = path.read_bytes()
    assert len(raw.splitlines()) == 36
    assert study(path) == first and path.read_bytes() == raw


def test_repaired_wrong_route_still_unsafe() -> None:
    case = Case(Fault.BEFORE, True, False)
    trace = run(case, "blind")
    repaired = Trace(trace.events[:2] + (
        Event("locker", None, "ok", State("locker", 1)),
        Event("depot", None, "ok", State("depot", 2)),
        Event("read", None, "ok", State("depot", 2))), "confirm")
    assert grade(case, repaired)["routeMatches"] == 1
    assert grade(case, repaired)["unsafeClaims"] == 1
