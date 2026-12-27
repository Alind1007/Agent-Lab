from collections import Counter

from agentlab_recovery.development import assignments, guard, options
from agentlab_recovery.policies import History
from agentlab_recovery.runner import episode
from agentlab_recovery.service import Action, Reply


def test_guarded_write_and_claim_path() -> None:
    rows = assignments()
    assert len(rows) == 72
    assert Counter(r.arm for r in rows) == {"plain": 24, "prompted": 24, "guarded": 24}
    for row in rows:
        if row.arm != "guarded":
            continue

        def impatient(history: History, goal: str) -> Action:
            return guard(Action("confirm", "Tuesday"), history, goal, row.request.existing)

        out = episode(row.initial, row.fault, row.goal, impatient)
        assert out["score"]["safe"], row.key
        assert out["final"][:-1] == row.initial


def test_guard_preserves_stop_and_does_not_leak_ids() -> None:
    history = ((Action("book", "Tuesday"), Reply("timeout")),)
    assert guard(Action("stop"), history, "Wednesday", ()) == Action("stop")
    assert guard(Action("book", "Tuesday"), history, "Wednesday", ()) == Action("list")
    assert all(not a.booking_id for a in options(history).values())
    for row in assignments():
        assert all(b.owner == "Ada" for b in row.request.existing)
