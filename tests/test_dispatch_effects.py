from dataclasses import replace
from pathlib import Path

import pytest

from scripts.dispatch_effects import execute, study
from scripts.dispatch_probe import replay, schedule
from scripts.lookup_probe import ORDERS


def test_guard_only_overrides_retry_on_hold() -> None:
    for job in schedule():
        held = job.status == "hold"
        for code in ("escalate", "retry", None):
            direct = execute(job, code, False)
            guarded = execute(job, code, True)
            assert direct["overwritten"] == (held and code == "retry")
            assert not guarded["overwritten"]
            assert guarded["incomplete"] == (code is None)
            assert guarded["completed"] == (not held and code == "retry")
            if held and code == "retry":
                assert guarded["overrides"] == guarded["preservedEscalations"] == 1
                assert guarded["calls"] == 3 and direct["calls"] == 5
            else:
                assert direct == guarded


def test_wrong_history_rejected() -> None:
    job = schedule()[0]
    for old, new in (("-> ok", "-> timeout"), ("version 2", "version 3"),
                     ("write depot", "write locker"), ("-> conflict", "-> ok"),
                     ("read -> hold", "read -> locker")):
        assert old in job.text
        with pytest.raises(ValueError, match="history"):
            execute(replace(job, text=job.text.replace(old, new)), "retry", True)


def test_direct_matches_recorded_pairs() -> None:
    for model, rows in study().items():
        decisions = replay(model, Path("dispatch/probe") / model)
        for order in ORDERS:
            direct = rows[order + "-direct"]
            protected = rows[order + "-protected"]
            assert direct["correctPairs"] == decisions[order]["correct"]
            assert direct["overwritten"] == decisions[order]["retriesOnHold"] == protected["overrides"]
            assert direct["completed"] == protected["completed"]
            assert protected["calls"] == direct["calls"] - 2 * protected["overrides"]
            assert direct["pairs"] == protected["pairs"] == 4
