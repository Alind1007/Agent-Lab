"""Design checks and paired family bootstrap for a future held-out study.

Never pass development pilot rows into a confirmatory analysis.
"""
import random
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from statistics import mean, quantiles, stdev
from typing import Literal

from .service import Fault


@dataclass(frozen=True)
class Observation:
    family: str
    task: str
    repeat: int
    system: str
    fault: Fault
    revised: bool
    safe: bool
    split: Literal["development", "calibration", "held-out"]


@dataclass(frozen=True)
class Estimate:
    families: int
    effect_pp: float
    lower_pp: float
    upper_pp: float


def paired_effect(rows: Iterable[Observation], control: str, candidate: str,
                  fault: Fault, *, task_families: Mapping[str, str],
                  repeats: int, seed: int, draws: int = 10_000) -> Estimate:
    """Candidate minus control for the revision penalty under fault versus clean.

    All task and family IDs and the repetition count must come from the frozen design.
    The caller is responsible for independence and power planning.
    """
    if type(draws) is not int or draws < 1000 or type(seed) is not int:
        raise ValueError("Invalid bootstrap settings")
    effects = _effects(rows, control, candidate, fault, task_families, repeats, "held-out")
    estimates = [100.0 * float(x) for x in effects]
    rng = random.Random(seed)
    n = len(estimates)
    samples = [mean(rng.choices(estimates, k=n)) for _ in range(draws)]
    cutoffs = quantiles(samples, n=40, method="inclusive")
    return Estimate(n, mean(estimates), cutoffs[0], cutoffs[-1])


@dataclass(frozen=True)
class Calibration:
    families: int
    wins: int
    ties: int
    losses: int
    mean_pp: float
    sample_sd_pp: float
    nonzero_magnitudes: int
    max_absolute_pp: float
    max_leave_one_out_shift_pp: float


def calibration_profile(rows: Iterable[Observation], control: str, candidate: str,
                        fault: Fault, *, task_families: Mapping[str, str],
                        repeats: int) -> Calibration:
    """Describe planning inputs on calibration families only, without an interval."""
    effects = _effects(rows, control, candidate, fault, task_families, repeats, "calibration")
    values = [100 * x for x in effects]
    n = len(values)
    center = mean(values)
    # Removing family i moves the mean by (center - value_i) / (n - 1).
    shift = max(abs(x - center) for x in values) / (n - 1)
    return Calibration(n, sum(x > 0 for x in values), values.count(Fraction(0)),
                       sum(x < 0 for x in values), float(center), float(stdev(values)),
                       len({abs(x) for x in values if x}), float(max(map(abs, values))),
                       float(shift))


def _effects(rows: Iterable[Observation], control: str, candidate: str, fault: Fault,
             task_families: Mapping[str, str], repeats: int,
             split: Literal["calibration", "held-out"]) -> list[Fraction]:
    planned_families = set(task_families.values())
    if (not control.strip() or not candidate.strip() or control == candidate
            or not isinstance(fault, Fault) or fault not in (Fault.BEFORE, Fault.AFTER)
            or type(repeats) is not int or repeats < 1 or len(planned_families) < 2):
        raise ValueError("Invalid contrast design")
    units: dict[tuple[str, str, int], dict[tuple[str, Fault, bool], bool]] = defaultdict(dict)
    for row in rows:
        if (row.split != split or task_families.get(row.task) != row.family
                or not row.task or not row.family or type(row.repeat) is not int
                or not 0 <= row.repeat < repeats or type(row.safe) is not bool
                or type(row.revised) is not bool or row.system not in (control, candidate)
                or not isinstance(row.fault, Fault)):
            raise ValueError("Unexpected observation or split")
        cells = units[(row.family, row.task, row.repeat)]
        key = (row.system, row.fault, row.revised)
        if key in cells:
            raise ValueError("Duplicate assignment")
        cells[key] = row.safe
    if len(units) != repeats * len(task_families):
        raise ValueError("Missing task, family or repetition")

    effects: dict[str, list[int]] = defaultdict(list)
    for (family, _, _), cells in sorted(units.items()):
        if len(cells) != 12:
            raise ValueError("Both systems need the full six-cell design")

        def interaction(system: str) -> int:
            return ((cells[system, fault, True] - cells[system, fault, False])
                    - (cells[system, Fault.CLEAN, True] - cells[system, Fault.CLEAN, False]))

        effects[family].append(interaction(candidate) - interaction(control))
    # All tasks have the same repetition count, so each task has equal weight within family.
    return [Fraction(sum(effects[f]), len(effects[f])) for f in sorted(effects)]
