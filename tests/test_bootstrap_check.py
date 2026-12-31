from itertools import product

import pytest

from agentlab_recovery.inference import paired_effect
from agentlab_recovery.service import Fault
from scripts.bootstrap_check import boundary, distribution, fixture


def test_boundary_matches_all_possible_compositions() -> None:
    n = 12
    options = []
    for active in range(n+1):
        for wins in range(active+1):
            counts = distribution(n, active, wins)
            assert sum(counts) == n**n
            options.append((40 * sum(counts[:n+1]) - n**n, active, wins))
    for (a, w), sign in zip(boundary(n), (False, True), strict=True):
        assert (a, w) == min((abs(d), k, j) for d, k, j in options if (d < 0) == sign)[1:]


def test_distribution_of_bootstrap_sums() -> None:
    scores = (1, 1, -1, 0)
    sums = [sum(draw) for draw in product(scores, repeat=4)]
    assert distribution(4, 3, 2) == [sums.count(k) for k in range(-4, 5)]
    with pytest.raises(ValueError):
        distribution(4, 2, 3)


def test_synthetic_cells_and_estimator() -> None:
    rows, mapping = fixture(4, 3, 2)
    assert len(rows) == 4 * 4 * 12
    for fault, expected in ((Fault.AFTER, 6.25), (Fault.BEFORE, 0)):
        result = paired_effect(rows, "base", "new", fault, task_families=mapping,
                               repeats=4, seed=0, draws=1000)
        assert result.effect_pp == expected
