import json

from agentlab_recovery.rights import cases
from scripts.balanced_replay import ROOT
from scripts.response_coverage import coverage, family_map
from scripts.response_stress import exposure


def test_duplicate_receipts_and_unchanged_task_family() -> None:
    rows = [exposure(c, "withdraw", "keep") for c in cases()
            if c.key in {"repair/keep/after", "repair/keep/clean"}]
    assert len(rows) == 2 and rows[0] is not None and rows[1] is not None
    families = family_map()
    assert families["repair"] != "keep"
    assert coverage([rows[0], rows[0], rows[1]], families) == dict(
        paths=3, assignments=2, updates=1, tasks=1, families=1, keep=3)


def test_omission_accounting() -> None:
    report = json.loads((ROOT / "response/coverage.json").read_text())
    summary = json.loads((ROOT / "response/scope/summary.json").read_text())
    assert report["conditions"].keys() == summary.keys()
    for name, row in report["conditions"].items():
        assert set(row["omit"]) == set(family_map().values())
        # Each observation survives exactly three deletions of a single family.
        for key, total in row["full"].items():
            assert sum(part[key] for part in row["omit"].values()) == 3 * total
        for key in ("lost", "prevented", "wrongBefore", "wrongAfter"):
            assert sum(part[key] for part in row["omit"].values()) == 3 * summary[name][key]
