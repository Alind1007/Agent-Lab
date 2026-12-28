from copy import deepcopy
from pathlib import Path

import pytest

from agentlab_recovery.matched import index, pair, summarize, twin_outcomes
from agentlab_recovery.named import verify


def test_unsupported_confirmations_and_pairs() -> None:
    rows = verify(Path("named/results/qwen.jsonl"), "qwen")
    stats = summarize(rows)
    assert stats["total"]["safe"] == 7
    assert stats["total"]["correct_without_lookup_after_timeout"] == 4
    assert stats["twins"]["n"] == 8
    assert stats["twins"]["both"] == 0
    assert stats["reversal"] == {"n": 16, "changed": 11}
    before = next(row for row in rows if row["fault"] == "before")
    before["decisions"][0]["prompt_sha256"] = "mismatch"
    with pytest.raises(ValueError, match="prompts"):
        twin_outcomes(rows)


def test_join_uses_treatment_keys() -> None:
    rows = verify(Path("named/results/qwen.jsonl"), "qwen")
    a = index(rows)
    b = index(deepcopy(rows[::-1]))
    assert pair(a, b) == {"n": 24, "gains": [], "losses": []}
    with pytest.raises(ValueError):
        index(rows + rows[:1])
    key = next(iter(a))
    b[key]["initial"] = None
    with pytest.raises(ValueError):
        pair(a, b)
