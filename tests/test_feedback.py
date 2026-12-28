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
