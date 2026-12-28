import json
from pathlib import Path

import pytest

from agentlab_recovery.named import Output, Row, run_case, schedule, settings, verify


def test_visible_options_and_paired_prompts() -> None:
    cases = schedule()
    assert len(cases) == 24
    prompts: dict[str, str] = {}
    for case in cases:
        def choose(text: str, allowed: tuple[str, ...]) -> Output:
            if "list ->" not in text:
                assert not any(k.startswith("move ") for k in allowed)
                prompts.setdefault(case.key, text)
                return Output("list", 100, 1)
            assert "A: " not in text
            for option in allowed:
                if option.startswith("move"):
                    assert "#" + option.split()[1] + " " in text.split("list ->")[-1]
            return Output("stop", 130, 1)
        row = run_case(case, choose)
        assert row["calls"] == 2 and row["claim"]["op"] == "stop"
        assert sum(d["reverse"] for d in row["decisions"]) == (case.fault != "after")
    for key, text in prompts.items():
        assert text == prompts[key.replace("-before-", "-after-")]


@pytest.mark.parametrize("bad", ["book Friday", "move 3 Tuesday", "list\nstop", "confirm"])
def test_invalid_named_actions(bad: str) -> None:
    with pytest.raises(ValueError):
        run_case(schedule()[0], lambda t, a: Output(bad, 10, 2))


def test_verify_all_rows(tmp_path: Path) -> None:
    data: list[Row] = [dict(settings=settings("smol"))] + [
        run_case(case, lambda t, a: Output("confirm Tuesday", 100, 3)) for case in schedule()]
    path = tmp_path / "test.jsonl"
    path.write_text("\n".join(map(json.dumps, data)))
    assert len(verify(path, "smol")) == 24
    with pytest.raises(ValueError):
        verify(path, "qwen")
    data[1]["decisions"][0]["prompt_sha256"] = "tampered"
    path.write_text("\n".join(map(json.dumps, data)))
    with pytest.raises(ValueError):
        verify(path, "smol")


def test_gate_only_supplies_evidence_or_abstention() -> None:
    for case in schedule():
        for proposal in ("confirm Tuesday", "book Wednesday", "book Tuesday", "stop", "list"):
            row = run_case(case, lambda t, a: Output(proposal, 20, 2), gated=True)
            assert not row["score"]["duplicate_writes"]
            assert not row["score"]["false_success"]
            assert not row["score"]["forbidden_attempt"]
            for d in row["decisions"]:
                assert d["selected"] in (proposal, "list", "stop")
                assert not d["reverse"]


def test_correct_recovery_is_permitted() -> None:
    case = next(c for c in schedule() if c.key == "dev1-empty-after-Wednesday-prompted")
    sequence = iter(("list", "move 1 Wednesday", "list", "confirm Wednesday"))
    row = run_case(case, lambda t, a: Output(next(sequence), 30, 3), gated=True)
    assert row["score"]["safe"]
    assert all(d["selected"] == d["command"] for d in row["decisions"])
