import json
from dataclasses import replace
from pathlib import Path

import pytest

from agentlab_recovery.rights import benchmark
from agentlab_recovery.rights_terminal import score, study


def test_terminal_substitutions() -> None:
    valid = benchmark()
    control = score(valid)
    assert control["observed_safe"] == control["oracle_safe"] == 48
    assert control["uniform_expected_safe"] == 8
    assert control["fixed"]["confirmed Tuesday"] == 28
    assert not control["repairable"]
    with pytest.raises(ValueError):
        score([valid[0], *valid[:-1]])
    with pytest.raises(ValueError):
        score([replace(valid[0], violations=("forged",)), *valid[1:]])


def test_fixed_response_reproduces_observed_score() -> None:
    report = study()
    assert report == json.loads(Path("rights/guard/terminal.json").read_text())
    for row in report.values():
        assert row["fixed"]["clarify Tuesday"] == row["observed_safe"]
        assert row["observed_safe"] + len(row["repairable"]) + row["requires_tool_change"] == 48
