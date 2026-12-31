"""Compare synthetic boundary cases using the real estimator and full resampling."""
import json
from itertools import product

from agentlab_recovery.inference import Observation, paired_effect
from agentlab_recovery.service import Fault
from scripts.family_design import thresholds

N = 32
SEEDS = tuple(range(12))


def distribution(n: int, active: int, wins: int) -> list[int]:
    """Coefficients indexed from -n through n in increments of one nonzero unit."""
    if not 0 <= wins <= active <= n or n < 2:
        raise ValueError("Invalid counts")
    counts = [1]
    for _ in range(n):
        new = [0] * (len(counts) + 2)
        for j, count in enumerate(counts):
            new[j] += count * (active - wins)
            new[j+1] += count * (n - active)
            new[j+2] += count * wins
        counts = new
    return counts


def boundary(n: int) -> list[tuple[int, int]]:
    candidates = []
    for active, cut in enumerate(thresholds(n)):
        for wins in (cut - 1, cut):
            if wins <= active:
                weight = sum(distribution(n, active, wins)[:n+1])
                candidates.append((40 * weight - n**n, active, wins))
    return [min((abs(delta), a, w) for delta, a, w in candidates if (delta < 0) == side)[1:]
            for side in (False, True)]


def fixture(n: int, active: int, wins: int) -> tuple[list[Observation], dict[str, str]]:
    # Synthetic input only. The production estimator requires the held-out split tag.
    families = {f"synthetic-{i:03}": f"group-{i:03}" for i in range(n)}
    rows = []
    for i, task in enumerate(families):
        for repeat, system, fault, revised in product(range(4), ("base", "new"), Fault, (False, True)):
            # One switched outcome in four matched repeats gives a 25-point interaction.
            fail = (i < active and repeat == 0 and fault == Fault.AFTER and revised
                    and system == ("base" if i < wins else "new"))
            rows.append(Observation(families[task], task, repeat, system, fault, revised, not fail, "held-out"))
    return rows, families


def run(n: int, active: int, wins: int) -> dict[str, object]:
    counts = distribution(n, active, wins)
    nonpositive = sum(counts[:n+1])
    mass = 0
    for j, count in enumerate(counts):
        mass += count
        if mass * 40 >= n**n:
            break
    exact = (j - n) * 25 / n
    rows, families = fixture(n, active, wins)
    lower = []
    for seed in SEEDS:
        estimate = paired_effect(rows, "base", "new", Fault.AFTER, task_families=families,
                                 repeats=4, seed=seed)
        if estimate.effect_pp != (2*wins-active)*25/n:
            raise ValueError("Incorrect synthetic contrast")
        lower.append(estimate.lower_pp)
    return dict(families=n, wins=wins, losses=active-wins, ties=n-active,
                effectPP=(2*wins-active)*25/n, nonpositiveMass=nonpositive/n**n,
                exactLowerPP=exact, lowerPP=lower, positiveRuns=sum(x > 0 for x in lower))


if __name__ == "__main__":
    print(json.dumps(dict(synthetic=True, seeds=SEEDS, draws=10000,
                          cases=[run(N, a, w) for a, w in boundary(N)]), indent=2))
