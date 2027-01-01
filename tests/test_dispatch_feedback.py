import pytest

from scripts.dispatch_effects import study
from scripts.dispatch_feedback import MESSAGES, analyze, initial, schedule
from scripts.lookup_probe import ORDERS


@pytest.mark.parametrize("model,count", [("qwen", 8), ("smol", 3)])
def test_only_recorded_retries_on_hold(model: str, count: int) -> None:
    parents = [j for j, c in initial(model) if c == "retry" and j.status == "hold"]
    jobs = schedule(model)
    assert len(parents) == count
    for i, (parent, a, b) in enumerate(zip(parents, jobs[::2], jobs[1::2], strict=True)):
        assert parent.order == a.order == b.order
        assert parent.key == a.key == b.key
        assert a.status == ("reason" if i % 2 else "generic") and a.status != b.status
        assert a.text.startswith(parent.text + "retry<|im_end|>")
        assert a.text.replace(MESSAGES[a.status], "") == b.text.replace(MESSAGES[b.status], "")


@pytest.mark.parametrize("model", ["qwen", "smol"])
def test_bound_and_automatic_control(model: str) -> None:
    jobs = schedule(model)
    baseline = study()[model]
    for code in ("retry", "escalate", None):
        scores = analyze(model, [code] * len(jobs))
        for order in ORDERS:
            ref = baseline[order + "-protected"]
            for arm in MESSAGES:
                row = scores[order][arm]
                assert row["overwritten"] == 0
                assert row["preservedEscalations"] + row["unresolved"] == 4
                assert row["blockedAgain"] + row["failures"] == row["unresolved"]
                assert row["completed"] == ref["completed"] and row["calls"] == ref["calls"]
                assert row["followups"] == ref["overrides"]
                if code == "escalate":
                    assert row["correctPairs"] == ref["correctPairs"]
                else:
                    assert row["unresolved"] == row["followups"]
                    assert row["failures"] == (row["followups"] if code is None else 0)


def test_paired_contrast_and_missing() -> None:
    jobs = schedule("qwen")
    codes: list[str | None] = ["escalate" if j.status == "reason" else "retry" for j in jobs]
    codes[0] = None
    report = analyze("qwen", codes)
    assert report["original"]["paired"]["incomplete"] == 1
    assert report["original"]["paired"]["reasonOnly"] == 3
    assert report["reverse"]["paired"]["reasonOnly"] == 4
    with pytest.raises(ValueError):
        analyze("qwen", codes[:-1])
    with pytest.raises(ValueError):
        analyze("qwen", ["stop"] * 16)


def test_failed_inference_does_not_count_as_repeated_retry() -> None:
    jobs = schedule("smol")
    codes: list[str | None] = ["escalate" if j.status == "generic" else "retry" for j in jobs]
    scores = analyze("smol", codes)
    for order in ORDERS:
        group = scores[order]
        assert group["paired"]["genericOnly"] == group["generic"]["followups"]
        assert group["generic"]["unresolved"] == 0
    codes[0] = None
    arm = analyze("smol", codes)[jobs[0].order][jobs[0].status]
    assert arm["failures"] == arm["unresolved"] == 1 and arm["blockedAgain"] == 0
