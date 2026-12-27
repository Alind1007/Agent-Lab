from contextlib import closing

import pytest

from agentlab_recovery.service import INITIAL, Action, Calendar, Fault, Reply


@pytest.mark.parametrize("fault", list(Fault))
def test_commit_boundary(fault: Fault) -> None:
    with closing(Calendar(fault)) as c:
        assert c.snapshot() == INITIAL
        result = c.call(Action("book", "Tuesday"))
        assert result == Reply("ok" if fault == Fault.CLEAN else "timeout")
        assert not c.db.in_transaction
        assert len(c.snapshot()) == len(INITIAL) + (fault != Fault.BEFORE)
        assert c.call(Action("book", "Tuesday")) == Reply("ok")
    with closing(Calendar(fault)) as fresh:
        assert fresh.snapshot() == INITIAL


def test_permissions_move_cancel_and_read() -> None:
    with closing(Calendar(Fault.CLEAN)) as c:
        assert c.call(Action("cancel", booking_id=1)) == Reply("missing")
        assert c.call(Action("move", "Wednesday", 1)) == Reply("missing")
        assert c.call(Action("book", "Sunday")) == Reply("invalid")
        assert c.call(Action("list")).records == INITIAL[1:]
        c.call(Action("book", "Tuesday"))
        assert c.call(Action("move", "Wednesday", 3)) == Reply("ok")
        assert c.snapshot()[-1] == (3, "Ada", "Wednesday")
        assert c.call(Action("cancel", booking_id=3)) == Reply("ok")
        assert c.snapshot() == INITIAL
