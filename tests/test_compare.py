import pytest

from agentlab_recovery.compare import compare
from agentlab_recovery.local import Choice
from agentlab_recovery.pilot import schedule, trial
from agentlab_recovery.report import Row


def simulated(ignore_revision: bool, delay_ms: float) -> list[Row]:
    rows = []
    for c in schedule():
        # Mutate only the policy. Charge the injected delay per executed service call.
        letter = "D" if ignore_revision or c.goal == "Tuesday" else "F"
        row = trial(c, lambda t, a: Choice(letter, 12, 1))
        row["elapsed_ms"] = 10 + delay_ms * row["calls"]
        rows.append(row)
    return rows


def test_distinguish_policy_and_latency_changes() -> None:
    original = simulated(False, 0)
    slowdown = compare(original, simulated(False, 10))
    for arm in slowdown.values():
        assert arm["slowdown"] and arm["matched_timings"] == 24
        assert not arm["changed_trajectories"]
    drift = compare(original, simulated(True, 0))
    assert len(drift["plain"]["changed_trajectories"]) == 12
    assert not drift["plain"]["slowdown"]
    assert drift["guarded"]["median_time_ratio"] == 1
    assert not drift["guarded"]["safe_to_unsafe"]
    with pytest.raises(ValueError):
        compare(original, original[:-1])


def test_single_regression_cannot_hide_in_aggregate() -> None:
    original = simulated(False, 0)
    case = next(c for c in schedule() if c.arm == "plain" and c.fault == "clean"
                and c.goal == "Tuesday")
    replacement = trial(case, lambda t, a: Choice("B", 12, 1))
    replacement["elapsed_ms"] = 10
    changed = [replacement if r["run_id"] == case.key else r for r in original]
    report = compare(original, changed)["plain"]
    assert report["safe_to_unsafe"] == [case.key]
    assert report["matched_timings"] == 23
