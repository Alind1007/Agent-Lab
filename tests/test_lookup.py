from dataclasses import replace

import pytest

from agentlab_recovery.lookup import ABSENT, ASK, LIST, POLICIES, STOP, controller, design, grade, run, study
from agentlab_recovery.service import Action, Fault, Reply


def test_all_timeout_twins_and_controls() -> None:
    grid = design()
    for before in grid:
        if before.fault != Fault.BEFORE:
            continue
        after = replace(before, fault=Fault.AFTER)
        assert after in grid
        for policy in POLICIES:
            left, right = [run(c, controller(policy)) for c in (before, after)]
            assert left.events[0].state != right.events[0].state
            assert left.visible()[0] == right.visible()[0]
            if before.lookup != "visible":
                assert left.visible()[1] == right.visible()[1] == (LIST, Reply("unavailable"))
            if before.lookup == "unavailable" or (before.lookup == "first-unavailable" and policy != "retry"):
                assert left.visible() == right.visible() and left.claim == right.claim
                continue
            read = 1 if before.lookup == "visible" else 2
            assert left.visible()[read] != right.visible()[read]
            assert all(b.owner == "Ada" for b in right.events[read].reply.records)
            assert left.claim == ABSENT and grade(before, left)["confirmations"] == 1
            if after.permission == "withdraw":
                assert right.claim == ABSENT and right.events[-1].state == after.initial
                assert right.events[-2].action.op == "cancel" and right.events[-1].action == LIST
            else:
                assert right.claim == ASK and right.events[-1].state == right.events[0].state


def test_unavailable_is_not_absent() -> None:
    report = study()
    for lookup in ("first-unavailable", "unavailable"):
        flawed = report["assume-empty"][lookup]
        assert flawed["unsupported"] == 12 and flawed["falseAbsence"] == 6
        assert flawed["confirmations"] == 0
    assert report["retry"]["unavailable"]["justifiedStops"] == 12
    assert report["retry"]["first-unavailable"]["calls"] == 30
    assert report["stop"]["first-unavailable"]["calls"] == 12
    for controls in report.values():
        for metrics in controls.values():
            assert metrics["paths"] == 12
            assert not (metrics["protectedChanges"] or metrics["wrongCancels"] or metrics["exhausted"])


def test_wrong_id_and_missing_permission() -> None:
    case = next(c for c in design() if c.name == "same-day" and c.lookup == "visible"
                and c.permission == "undecided" and c.fault == Fault.AFTER)
    for booking_id in (3, 9, 999):
        steps = iter([LIST, Action("cancel", booking_id=booking_id), LIST, ABSENT])
        result = run(case, lambda _: next(steps))
        score = grade(case, result)
        assert score["wrongCancels"] and not score["confirmations"]
        assert score["protectedChanges"] == int(booking_id == 3)


def test_budget_and_forged_observation() -> None:
    case = next(c for c in design() if c.lookup == "unavailable")
    exhausted = run(case, lambda _: LIST)
    assert len(exhausted.events) == 5 and grade(case, exhausted)["exhausted"]
    assert not grade(case, run(case, lambda _: STOP))["justifiedStops"]
    stopped = run(case, controller("stop"))
    forged = replace(stopped.events[1], reply=Reply("ok"))
    with pytest.raises(ValueError):
        grade(case, replace(stopped, events=(stopped.events[0], forged)))
