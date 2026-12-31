from dataclasses import replace
from itertools import product

import pytest

from agentlab_recovery.rights import View, cases, run
from agentlab_recovery.rights_intent import LABELS
from agentlab_recovery.rights_response import Assisted
from agentlab_recovery.service import Action, Booking, Reply
from scripts.clarification import replay


def test_all_prediction_pairs_with_one_answer() -> None:
    for case in cases():
        for a, b in product([*LABELS, None], repeat=2):
            before = replay(case, a, b, "all")
            stopped = replay(case, a, b, "stop")
            received = []

            def respond(question: Action) -> str:
                received.append(question)
                return case.target.slot if case.target.terminal == "confirmed" else "defer"

            result = run(case, Assisted(a, b, respond))
            if before == stopped:
                assert not received and result == before
            else:
                assert received == [before.claim]
                assert result.events[:len(before.events)] == before.events
                assert result.safe and result.claim.op == case.target.terminal
                assert len(result.events) - len(before.events) in (0, 1, 3)


@pytest.mark.parametrize("answer", [None, "defer", "cancel 6", "Wednesday", ""])
def test_no_implicit_move_or_cancellation(answer: str | None) -> None:
    case = next(c for c in cases() if c.key == "repair/keep/after")
    result = run(case, Assisted("withdraw", "keep", lambda _: answer))
    assert result.claim.op == ("clarify" if answer in (None, "defer") else "stop")
    assert result.final == result.events[0].state


def test_changed_read_or_failed_mutation_never_confirms() -> None:
    initial = Action("book", "Tuesday"), Reply("timeout")
    read = Action("list"), Reply("ok")
    view = View((), "Book Tuesday", "Keep it", (initial, read))
    policy = Assisted("keep", "withdraw", lambda _: "Tuesday")
    assert policy(view) == Action("list")
    changed = Action("list"), Reply("ok", (Booking(7, "Ada", "Tuesday"),))
    assert policy(replace(view, history=(*view.history, changed))) == Action("stop")
    for status in ("ok", "timeout"):
        policy = Assisted("keep", "withdraw", lambda _: "Tuesday")
        assert policy(view) == Action("list")
        refreshed = replace(view, history=(*view.history, read))
        write = policy(refreshed)
        assert write == Action("book", "Tuesday")
        attempted = replace(view, history=(*refreshed.history, (write, Reply(status))))
        if status == "timeout":
            assert policy(attempted) == Action("stop")
        else:
            assert policy(attempted) == Action("list")
            assert policy(replace(view, history=(*attempted.history, read))) == Action("stop")
