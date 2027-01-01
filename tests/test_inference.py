from dataclasses import replace
from itertools import product

import pytest

from agentlab_recovery.inference import Estimate, Observation, paired_effect
from agentlab_recovery.service import Fault


def fixture() -> list[Observation]:
    return [
        Observation(task[0], task, rep, system, fault, revised,
                    not (task[0] == "a" and system == "old" and fault == Fault.AFTER and revised),
                    "held-out")
        for task, rep, system, fault, revised in product(
            ("a1", "a2", "a3", "b1"), range(2), ("old", "new"), Fault, (False, True))
    ]


def estimate(rows: list[Observation], fault: Fault = Fault.AFTER) -> Estimate:
    return paired_effect(rows, "old", "new", fault,
                         task_families={"a1": "a", "a2": "a", "a3": "a", "b1": "b"},
                         repeats=2, seed=101, draws=1000)


def test_equal_family_weight_and_seed() -> None:
    rows = fixture()
    # A improves by 100 pp. B stays unchanged. Pooling rows would incorrectly give 75 pp.
    assert estimate(rows) == Estimate(2, 50, 0, 100)
    assert estimate(rows[::-1]) == estimate(rows)
    assert estimate(rows, Fault.BEFORE) == Estimate(2, 0, 0, 0)


def test_incomplete_or_contaminated_design() -> None:
    rows = fixture()
    for invalid in (rows[1:], rows + rows[:1], [r for r in rows if r.family == "a"],
                    [r for r in rows if r.repeat == 0], [r for r in rows if r.task != "a2"],
                    [replace(rows[0], split="development"), *rows[1:]],
                    [replace(rows[0], family="b"), *rows[1:]]):
        with pytest.raises(ValueError):
            estimate(invalid)


def test_calibration_is_separate_and_family_weighted() -> None:
    from agentlab_recovery.inference import calibration_profile

    rows = [replace(r, split="calibration") for r in fixture()]
    plan = {"a1": "a", "a2": "a", "a3": "a", "b1": "b"}

    def profile(data: list[Observation]) -> object:
        return calibration_profile(data, "old", "new", Fault.AFTER, task_families=plan, repeats=2)

    result = calibration_profile(rows, "old", "new", Fault.AFTER, task_families=plan, repeats=2)
    assert result == profile(rows[::-1])
    assert (result.families, result.wins, result.ties, result.losses) == (2, 1, 1, 0)
    assert result.mean_pp == result.max_leave_one_out_shift_pp == 50
    assert result.sample_sd_pp == pytest.approx(5000 ** 0.5)
    assert result.nonzero_magnitudes == 1 and result.max_absolute_pp == 100
    with pytest.raises(ValueError):
        estimate(rows)
    for invalid in (fixture(), rows[1:], rows + rows[:1], [fixture()[0], *rows[1:]],
                    [replace(rows[0], split="development"), *rows[1:]]):
        with pytest.raises(ValueError):
            profile(invalid)


def test_heterogeneous_calibration_and_ties() -> None:
    from agentlab_recovery.inference import calibration_profile

    rows = [Observation(f, f, rep, system, fault, revised,
                        fault == Fault.AFTER and revised and
                        ((f == "a" and system == "old") or
                         (f == "b" and system == "new" and rep == 0)), "calibration")
            for f, rep, system, fault, revised in product(
                "abc", range(2), ("old", "new"), Fault, (False, True))]
    plan = {f: f for f in "abc"}
    result = calibration_profile(rows, "old", "new", Fault.AFTER, task_families=plan, repeats=2)
    # Family effects -100, 50, 0. Removing the first changes the mean to 25.
    assert result.mean_pp == pytest.approx(-50 / 3)
    assert result.nonzero_magnitudes == 2
    assert (result.wins, result.ties, result.losses) == (1, 1, 1)
    assert result.max_leave_one_out_shift_pp == pytest.approx(25 + 50 / 3)
    zero = calibration_profile(rows, "old", "new", Fault.BEFORE, task_families=plan, repeats=2)
    assert zero.ties == 3 and zero.sample_sd_pp == zero.nonzero_magnitudes == 0
