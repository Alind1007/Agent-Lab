from itertools import product

import pytest

from scripts.family_design import positive, probability, thresholds


def test_full_bootstrap_by_enumeration() -> None:
    for n in range(2, 6):
        for active in range(n+1):
            for wins in range(active+1):
                scores = [1]*wins + [-1]*(active-wins) + [0]*(n-active)
                count = sum(sum(sample) <= 0 for sample in product(scores, repeat=n))
                expected = count * 40 < n**n
                assert positive(n, active, wins) == expected
                assert (wins >= thresholds(n)[active]) == expected


def test_weighted_scenarios() -> None:
    n = 4
    expected = 0.0
    mass = {-1: 0.15, 0: 0.5, 1: 0.35}
    for observed in product(mass, repeat=n):
        if sum(sum(x) <= 0 for x in product(observed, repeat=n)) * 40 < n**n:
            weight = 1.0
            for x in observed:
                weight *= mass[x]
            expected += weight
    assert probability(n, 0.5, 5) == pytest.approx(expected)
    assert probability(n, 1, 0) == 0
    assert probability(n, 0, 25) == 1
    assert probability(n, 0, -25) == 0
    with pytest.raises(ValueError):
        probability(12, 0.9, 10)
    with pytest.raises(ValueError):
        probability(1, 0, 0)


def test_large_thresholds_against_integer_convolution() -> None:
    for n, active in ((16, 7), (64, 32), (96, 80), (160, 128)):
        cut = thresholds(n)[active]
        for wins in (cut - 1, cut):
            ways = [1]
            for _ in range(n):
                new = [0] * (len(ways) + 2)
                for i, count in enumerate(ways):
                    new[i] += count * (active - wins)
                    new[i+1] += count * (n - active)
                    new[i+2] += count * wins
                ways = new
            assert sum(ways) == n**n
            assert (40 * sum(ways[:n+1]) < n**n) == (wins == cut)


def test_published_table_matches_grid() -> None:
    import json
    from pathlib import Path

    grid = json.loads(Path("research/family_design.json").read_text())
    table = Path("research/FAMILY_DESIGN.md").read_text(encoding="utf-8").splitlines()
    rows = [line for line in table if " pp |" in line]
    assert len(rows) == 6
    for line in rows:
        mean, tie, *values = [cell.strip() for cell in line.strip("|").split("|")]
        selected = [r for r in grid if r["meanPP"] == int(mean.split()[0])
                    and r["tie"] == int(tie.rstrip("%")) / 100]
        assert values == [f'{100*r["positiveLowerProbability"]:.1f}' for r in selected]
