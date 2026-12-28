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
