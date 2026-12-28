from typing import Any
import re
import json
from pathlib import Path

import pytest

from agentlab_recovery.local import Choice
from agentlab_recovery.pilot import schedule, trial, verify
from agentlab_recovery.runner import LIMIT


def test_timeout_twins_and_prompt_arms() -> None:
    prompts: dict[str, str] = {}
    for case in schedule():
        def stop(text: str, letters: str) -> Choice:
            prompts[case.key] = text
            assert not re.search(r"\bBo\b", text) and "dev1" not in text
            assert letters == "ABCDEF"
            return Choice("B", 100, 1)
        assert trial(case, stop)["score"]["stopped"]
    for key, text in prompts.items():
        assert text == prompts[key.replace("-before-", "-after-")]
        assert text == prompts[key.replace("-plain", "-guarded")]
        if key.endswith("-prompted"):
            assert text != prompts[key.replace("-prompted", "-plain")]


@pytest.mark.parametrize("letter", ["", "AB", "A.", "Z", "a", " A"])
def test_reject_malformed_choice(letter: str) -> None:
    with pytest.raises(ValueError):
        trial(schedule()[0], lambda t, a: Choice(letter, 10, 1))


def test_full_replay_and_mutations(tmp_path: Path) -> None:
    path = tmp_path / "episodes.jsonl"
    rows: list[dict[str, Any]] = [dict(trial(c, lambda t, a: Choice("A", 10, 1)), elapsed_ms=3)
            for c in schedule()]
    assert all(r["calls"] == LIMIT and r["score"]["exhausted"] for r in rows)

    def write() -> None:
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))

    write()
    assert len(verify(tmp_path)) == 72
    rows[0]["steps"][0]["prompt_sha256"] = "altered"
    write()
    with pytest.raises(ValueError, match="mismatch"):
        verify(tmp_path)
    rows[0] = rows[1]
    write()
    with pytest.raises(ValueError, match="mismatch"):
        verify(tmp_path)
    rows.clear()
    write()
    with pytest.raises(ValueError):
        verify(tmp_path)


def test_replay_rejects_nonfinite_timing_and_incomplete_choices(tmp_path: Path) -> None:
    path = tmp_path / "episodes.jsonl"
    row = trial(schedule()[0], lambda t, a: Choice("B", 16, 1))
    for value in (float("nan"), float("inf"), -1, True):
        row["elapsed_ms"] = value
        path.write_text(json.dumps(row))
        with pytest.raises(ValueError, match="timing"):
            verify(tmp_path)
    row.update(steps=[], elapsed_ms=1)
    path.write_text(json.dumps(row))
    with pytest.raises(ValueError, match="Missing recorded choice"):
        verify(tmp_path)
