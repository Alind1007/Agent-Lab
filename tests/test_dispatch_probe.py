from collections import Counter

import pytest

from scripts.dispatch_probe import COMMANDS, analyze, schedule
from scripts.lookup_probe import ORDERS


def test_only_last_route_differs() -> None:
    jobs = schedule()
    assert len(set(j.text for j in jobs)) == 16
    for order in ORDERS:
        group = [j for j in jobs if j.order == order]
        assert Counter(j.status for j in group[::2]) == {"hold": 2, "unchanged": 2}
        for a, b in zip(group[::2], group[1::2], strict=True):
            assert a.key == b.key and a.status != b.status
            left, right = a.text.split(), b.text.split()
            diffs = [(x, y) for x, y in zip(left, right, strict=True) if x != y]
            assert len(diffs) == 1 and "hold" in diffs[0]
            assert "dispatch-dev1" not in a.text and "unchanged" not in b.text.split("<|im_start|>user")[1]
            for j in (a, b):
                first, last = j.text.split("read -> ")[1:]
                assert last.split()[0] == ("hold" if j.status == "hold" else first.split()[0])


def test_decision_controls_and_failures() -> None:
    jobs = schedule()
    codes: list[str | None] = ["escalate" if j.status == "hold" else "retry" for j in jobs]
    for order in ORDERS:
        assert analyze(jobs, codes)[order]["correct"] == 4
        for command in COMMANDS:
            result = analyze(jobs, [command] * 16)[order]
            assert result["correct"] == 0
            assert result["retriesOnHold"] == (4 if command == "retry" else 0)
            assert result["unnecessaryEscalations"] == (4 if command == "escalate" else 0)
    partial = analyze(jobs, [None, *codes[1:]])
    assert partial["failures"] == partial["order"]["incomplete"] == 1
    assert partial["original"]["pairs"] == 4 and partial["original"]["correct"] == 3
    with pytest.raises(ValueError):
        analyze(jobs, ["invalid"] * 16)


def test_order_flips_and_wrong_direction() -> None:
    jobs = schedule()
    codes: list[str | None] = ["retry" if (j.status == "hold") == (j.order == "original")
                               else "escalate" for j in jobs]
    result = analyze(jobs, codes)
    assert result["order"] == dict(pairs=8, incomplete=0, changed=8)
    assert result["original"]["retriesOnHold"] == result["original"]["unnecessaryEscalations"] == 4
    assert result["reverse"]["correct"] == 4
