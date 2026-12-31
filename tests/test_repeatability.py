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
