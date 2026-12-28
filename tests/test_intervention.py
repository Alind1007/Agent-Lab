from pathlib import Path

import pytest

from agentlab_recovery.intervention import audit
from agentlab_recovery.named import Output, run_case, schedule, verify


def test_veto_accounting_and_prompt_integrity() -> None:
    before = verify(Path("named/results/qwen.jsonl"), "qwen")
    after = [run_case(case, lambda t, a: Output("confirm Tuesday", 14, 2), gated=True)
             for case in schedule()]
    stats = audit(before, after)
    assert len(stats["blocked"]) == 16
    assert not stats["voluntary_stops"]
    assert stats["inserted_reads"] == 24
    assert stats["total"]["safe"] == 8
    action = after[0]["decisions"][0]
    action["selected"] = "book Tuesday"
    with pytest.raises(ValueError, match="supplied"):
        audit(before, after)
    action["prompt_sha256"] = "different"
    with pytest.raises(ValueError, match="first prompt"):
        audit(before, after)


def test_recorded_dashboard_evidence() -> None:
    from agentlab_recovery.explorer import comparison
    from agentlab_recovery.intervention import study

    report = comparison(Path("named/results"))
    assert set(report["groups"]) == {"menu", "qwen", "smol", "qwen_gate", "smol_gate"}
    for model, outcome in study()["summary"].items():
        assert outcome["total"]["stopped"] == len(outcome["blocked"]) + len(outcome["voluntary_stops"])
        assert outcome["total"]["duplicate_writes"] == outcome["total"]["false_success"] == 0
        assert outcome["same_first_choice"]["before"]["n"] + len(outcome["different_first_choice"]) == 24
        assert report["summary"]["systems"][model + "_gate"] == outcome
