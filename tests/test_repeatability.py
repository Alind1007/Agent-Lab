from pathlib import Path
from typing import Any

from scripts.repeatability import TARGETS, design, summarize, valid


def test_repeatability_design() -> None:
    rows = design()
    assert len(rows) == 128
    for i in range(0, 128, 16):
        block = rows[i:i+16]
        assert len({(r["arm"], r["cache"], r["start"]) for r, _ in block}) == 1
        assert [t for _, t in block[:8]] == [t for _, t in block[8:]]
        assert [r["index"] for r, _ in block[1::2]] == list(TARGETS) * 2
    for i in TARGETS:
        for role, expected in (("prior", 2), ("target", 1)):
            assert len({t for r, t in rows if r["index"] == i and r["role"] == role}) == expected


def test_one_factor_changes() -> None:
    for field, contrast in (("cache", "cache"), ("arm", "order"), ("start", "restart"), ("lap", "within")):
        answers: list[dict[str, Any]] = [
            dict(code="A" if row[field] in (0, "balanced") else "B", fresh=100, reused=0)
            for row, _ in design()]
        result = summarize(answers)
        assert len(result["comparisons"]) == 8
        for name, counts in result["comparisons"].items():
            assert counts == dict(pairs=16, incomplete=0, changed=16 if name.startswith(contrast) else 0)


def test_prior_failure_excludes_target() -> None:
    bad = dict(code=None, fresh=None, reused=None)
    assert valid(bad) and not valid(dict(bad, code="A"))
    assert not valid(dict(code="A", fresh=12, reused=-1))
    result = summarize([bad] + [dict(code="B", fresh=120, reused=0)] * 127)
    assert result["failures"] == 1
    assert sum(c["incomplete"] for c in result["comparisons"].values()) == 4


def test_replay_digest_and_order(tmp_path: 'Path') -> None:
    import json

    import pytest

    from scripts.balanced_replay import ROOT
    from scripts.repeatability import metadata, replay

    source = ROOT / "repeatability/qwen"
    data = (source / "records.jsonl").read_bytes()
    (tmp_path / "records.jsonl").write_bytes(data)
    (tmp_path / "manifest.json").write_bytes((source / "manifest.json").read_bytes())
    with pytest.raises(ValueError, match="manifest"):
        replay("smol", tmp_path)
    reordered = b"".join(reversed(data.splitlines(keepends=True)))
    (tmp_path / "records.jsonl").write_bytes(reordered)
    (tmp_path / "manifest.json").write_text(json.dumps(metadata("qwen", design(), reordered)))
    with pytest.raises(ValueError, match="misaligned"):
        replay("qwen", tmp_path)


def test_repair_decision_consequences() -> None:
    from scripts.balanced_replay import ROOT
    from scripts.repeatability_effects import study

    decisions = study("qwen", ROOT / "repeatability/qwen")["311"]["decisions"]
    assert all(path["safe"] for path in decisions["D"]["paths"])
    wrong = decisions["E"]["paths"]
    assert not any(path["safe"] for path in wrong)
    assert sum("cancel 6" in path["actions"] for path in wrong) == 2
