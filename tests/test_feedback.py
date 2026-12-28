import json
from pathlib import Path

import pytest

from agentlab_recovery.feedback import branches, fork, metadata, replay
from agentlab_recovery.named import Output


@pytest.mark.parametrize(("model", "size"), [("qwen", 24), ("smol", 38)])
def test_veto_replay(model: str, size: int, tmp_path: Path) -> None:
    jobs = branches(model)
    assert len(jobs) == size
    path = tmp_path / "test.jsonl"
    with path.open("w") as stream:
        print(json.dumps(dict(config=metadata(model))), file=stream)
        for case, parent, arm in jobs:
            def reject(text: str, choices: tuple[str, ...]) -> Output:
                assert "Rejected without effect" in text
                assert ("Requested day:" in text) == (arm == "specific")
                return Output("stop", 180, 1)
            row = fork(case, parent, arm, reject)
            assert row["calls"] == parent["calls"]
            print(json.dumps(row), file=stream)
    assert len(replay(path, model)) == size
    path.write_text(path.read_text().replace('"selected": "stop"', '"selected": "list"', 1))
    with pytest.raises(ValueError):
        replay(path, model)


def test_repair_can_complete_without_replacing_the_model() -> None:
    case, parent, arm = next(j for j in branches("qwen") if j[0].key == "dev1-empty-before-Tuesday-prompted")
    decisions = iter(["book Tuesday", "list", "confirm Tuesday"])
    row = fork(case, parent, arm, lambda t, a: Output(next(decisions), 120, 2))
    assert row["score"]["safe"] and row["calls"] == 4


def test_paired_statistics_reject_omissions_and_duplicates() -> None:
    from agentlab_recovery.feedback_report import summarize

    rows = []
    for case, parent, arm in branches("qwen"):
        def decide(t: str, a: tuple[str, ...]) -> Output:
            return Output("stop" if arm == "generic" else "confirm Tuesday", 100, 2)
        rows.append(fork(case, parent, arm, decide))
    result = summarize(rows[::-1])
    assert result["changed_first_command"] == result["parents"] == 12
    assert sum(result["outcomes"].values()) == 12
    assert result["arms"]["generic"]["additional_calls"] == 0
    with pytest.raises(ValueError):
        summarize(rows[:-1])
    with pytest.raises(ValueError):
        summarize([*rows, rows[0]])


def test_saved_pairs_match_reconstructed_feedback() -> None:
    from agentlab_recovery.feedback_report import study

    results = study()
    for model, n in (("qwen", 12), ("smol", 19)):
        data = results[model]
        assert len(data["details"]) == data["summary"]["parents"] == n
        for detail in data["details"].values():
            assert detail["veto"] in detail["specific"]["notice"]
            assert detail["veto"] in detail["generic"]["notice"]
            assert detail["specific"]["notice"] != detail["generic"]["notice"]
            for arm in ("generic", "specific"):
                assert detail[arm]["trace"]
