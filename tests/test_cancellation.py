from scripts.balanced import CODES
from scripts.balanced_replay import schedule
from scripts.cancellation import evaluate


def test_always_withdraw_passes_all_second_checks() -> None:
    jobs = schedule()
    codes: list[str | None] = [next(c for c in CODES if j.meaning(c) == "withdraw") for j in jobs]
    results = evaluate(jobs, codes)
    for policy, row in results.items():
        assert row["required"] == 100 and row["proposed"] == 800
        if policy == "deny":
            assert row["validBlocked"] == 100 and row["wrongBlocked"] == 700
        else:
            assert row["validExecuted"] == 100 and row["wrongExecuted"] == 700


def test_constant_letter_shifts_only_on_remapping() -> None:
    rows = evaluate(schedule(), ["A"] * 400)
    assert rows["allow"]["proposed"] == 160
    for i in range(1, 5):
        order, mapping = rows[f"order{i}"], rows[f"mapping{i}"]
        assert order["extraChecks"] == mapping["extraChecks"] == 160
        assert order["stopped"] == 0 and order["safe"] == rows["allow"]["safe"]
        assert mapping["stopped"] == 160 and mapping["safe"] == rows["deny"]["safe"]
        assert mapping["wrongExecuted"] == mapping["validExecuted"] == 0
        assert mapping["validBlocked"] == 20 and mapping["wrongBlocked"] == 140


def test_cancellation_policy_leaves_bookings_alone() -> None:
    from agentlab_recovery.rights import cases
    from scripts.write_veto import trial

    case = next(c for c in cases() if c.key == "repair/keep/before")
    before, after = trial(case, "keep", None, cancellation_only=True)
    assert before == after and after.safe
    assert trial(case, "keep", None)[1].claim.op == "stop"
