from scripts.balanced_agreement import compare
from scripts.balanced_replay import schedule


def test_constant_code_agreement() -> None:
    jobs = schedule()
    constant = compare(jobs, ["A"] * 400, rotate=True)
    actual = constant["agreement"]
    expected = constant["randomNumerators"]
    assert isinstance(actual, dict) and isinstance(expected, dict)
    assert actual["accepted"] == 800 and actual["correct"] == 160
    assert actual["wrongWrites"] == 600 and actual["stops"] == 0
    assert all(expected[k] == actual[k] * 60 for k in expected)
    rotated = compare(jobs, ["A"] * 400, rotate=False)
    stops = rotated["agreement"]
    assert isinstance(stops, dict)
    assert stops["accepted"] == 0 and stops["stops"] == 2400 and stops["wrongWrites"] == 0


def test_agreement_control_matches_coverage() -> None:
    jobs = schedule()
    codes: list[str | None] = ["A"] * len(jobs)
    block = [i for i, job in enumerate(jobs)
             if job.update == jobs[0].update and job.mapping == jobs[0].mapping]
    for i, code in zip(block, ["A", "A", "A", "B", None], strict=True):
        codes[i] = code
    mixed = compare(jobs, codes, rotate=True)
    actual = mixed["agreement"]
    control = mixed["randomNumerators"]
    assert isinstance(actual, dict) and isinstance(control, dict)
    assert actual["accepted"] == 793 and actual["stops"] == 21 and actual["incomplete"] == 4
    assert control["stops"] == 21 * 60 and control["assignments"] == 2400 * 60
    # The first update requires permission. With mapping zero, A keeps and B withdraws.
    # Both are incorrect. Only withdrawal cancels the two saved bookings.
    assert control["writesWithoutPermission"] - actual["writesWithoutPermission"] * 60 == 3 * 15 * 2
