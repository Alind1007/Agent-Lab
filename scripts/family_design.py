"""Synthetic planning scenarios for the paired family percentile interval."""
import json
from functools import lru_cache
from math import comb, fsum


def positive(n: int, active: int, wins: int) -> bool:
    """Is the lower 2.5% quantile of the full resampling distribution positive?"""
    if not 0 <= wins <= active <= n or n < 2:
        raise ValueError("Invalid family counts")
    losses, ties = active - wins, n - active
    if wins <= losses:
        return False
    # Count ordered bootstrap samples by the number of nonzero draws.
    # With k nonzero draws, at most floor(k/2) wins gives a nonpositive sum.
    # Maintain the weighted binomial cumulative count as k increases.
    nonpositive = 0
    cumulative = 1
    for k in range(n + 1):
        if k:
            j = k // 2
            if k % 2:
                cumulative = active * cumulative - comb(k-1, j) * wins**(j+1) * losses**j
            else:
                cumulative = active * cumulative + comb(k-1, j) * wins**j * losses**j
        nonpositive += comb(n, k) * ties**(n-k) * cumulative
    return bool(40 * nonpositive < n**n)


@lru_cache(maxsize=32)
def thresholds(n: int) -> tuple[int, ...]:
    """Minimum observed wins for each active count. active+1 means impossible."""
    if type(n) is not int or not 2 <= n <= 256:
        raise ValueError("Choose 2 to 256 independent families")
    cuts = []
    for active in range(n+1):
        # Replacing a loss by a win can only increase every matched resample.
        low, high = active // 2 + 1, active + 1
        while low < high:
            mid = (low + high) // 2
            if positive(n, active, mid):
                high = mid
            else:
                low = mid + 1
        cuts.append(low)
    return tuple(cuts)


def probability(n: int, tie: float, mean_pp: float, magnitude_pp: float = 25.0) -> float:
    """Chance a hypothetical study's lower percentile endpoint exceeds zero."""
    if not (0 <= tie <= 1 and 0 < magnitude_pp <= 400 and abs(mean_pp) <= (1-tie)*magnitude_pp):
        raise ValueError("Incompatible scenario")
    if tie == 1:
        thresholds(n)
        return 0.0
    p = (1 + mean_pp / ((1-tie) * magnitude_pp)) / 2
    terms = []
    for k, cut in enumerate(thresholds(n)):
        mass = comb(n, k) * (1-tie)**k * tie**(n-k)
        tail = fsum(comb(k, j) * p**j * (1-p)**(k-j) for j in range(cut, k+1))
        terms.append(mass * tail)
    return fsum(terms)


def scenarios() -> list[dict[str, float]]:
    return [dict(families=n, tie=tie, magnitudePP=25, meanPP=mean,
                 positiveLowerProbability=round(probability(n, tie, mean), 6))
            for tie in (0.2, 0.5) for mean in (0, 5, 10)
            for n in (8, 16, 32, 64, 96, 128, 160)]


if __name__ == "__main__":
    print(json.dumps(scenarios(), indent=2))
