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
