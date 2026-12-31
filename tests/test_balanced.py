"""Balanced development study controls, provenance and paired denominators."""
import json
from pathlib import Path

import pytest

from agentlab_recovery.named import Output
from agentlab_recovery.rights import cases
from scripts import balanced
from scripts.balanced import CODES
from scripts.balanced_replay import NAMES, analyze, encode, schedule, verify


def test_balanced_controls() -> None:
    jobs = schedule()
    truth = {case.update: case.intent for case in cases()}
    scripted = json.loads(Path("rights/intent/scripted.json").read_text())
    for policy, labels in (("ideal", [truth[j.update] for j in jobs]),
                           ("fixedPosition", [NAMES[j.order] for j in jobs]),
                           ("alwaysKeep", ["keep"] * 400), ("alwaysAsk", ["uncertain"] * 400),
                           ("fixedCode", [j.meaning("A") for j in jobs])):
        codes: list[str | None] = [next(c for c in CODES if job.meaning(c) == label)
                 for job, label in zip(jobs, labels, strict=True)]
        result = analyze(jobs, codes)
        assert {key: result[key] for key in scripted[policy]} == scripted[policy]
        shifts = result["shifts"]
        assert isinstance(shifts, list) and len(shifts) == 15
        if policy == "fixedCode":
            assert all(row["correct"] == 80 and row["wrongWrites"] == 300
                       for row in shifts)
        if policy == "ideal":
            assert result["writesWithoutPermission"] == result["missedQuestions"] == 0
            assert all(row["correct"] < 400 for row in shifts)


def test_balanced_failure() -> None:
    jobs = schedule()
    result = analyze(jobs, [None] + ["A"] * 399)
    assert result["position"] == dict(pairs=800, incomplete=4, changed=0)
    assert result["mapping"] == dict(pairs=800, incomplete=4, changed=796)
    counts = result["counts"]
    assert isinstance(counts, dict)
    assert counts["failures"] == 1 and counts["stops"] == 3 and counts["assignments"] == 1200


def test_balanced_manifest() -> None:
    jobs = schedule()
    data = encode(jobs, ["C"] * 400)
    meta = balanced.manifest("smol", [j.prompt for j in jobs], data)
    assert verify("smol", jobs, data, meta) == ["C"] * 400
    for altered in (data.replace(b'"C"', b'"A"', 1), data.replace(b'"C"', b'"F"', 1),
                    data.replace(b"Tuesday", b"Friday", 1), data + data, data[:2000]):
        with pytest.raises(ValueError):
            verify("smol", jobs, altered, meta)
    with pytest.raises(ValueError):
        verify("qwen", jobs, data, meta)
    with pytest.raises(ValueError):
        verify("smol", jobs, data, dict(meta, seed=99))


def test_balanced_decode(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def broken(text: str, commands: tuple[str, ...]) -> Output:
        assert commands == tuple("ABCDE")
        calls.append(text)
        if text == "fail":
            raise TimeoutError
        return Output(text, 100, 2)

    monkeypatch.setattr(balanced, "decode", broken)
    assert balanced.predict("A") == "A"
    assert balanced.predict("A ") is None
    assert balanced.predict("fail") is None
    assert calls == ["A", "A ", "fail"]


def test_balanced_view() -> None:
    from scripts.balanced_view import page

    html = page(schedule(), {"qwen": ["A"] * 400, "smol": [None] * 400})
    assert html.count("<article>") == 16
    assert html.count("<pre>") == 400
    assert html.count('<td class="') == 800
    assert html.count('<td class="hit">') == 80
    assert html.count("<b>stop</b>") == 400
    assert "<|im_start|>" not in html and "&lt;|im_start|&gt;" in html
    assert "<script" not in html and "https://" not in html
