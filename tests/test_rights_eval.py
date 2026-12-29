from dataclasses import asdict
from pathlib import Path

import pytest

from agentlab_recovery.named import Output
from agentlab_recovery.rights_eval import (
    canonical, collect, evaluate, metrics, replay, report, schedule, settings, verify,
)


def stop(text: str, commands: tuple[str, ...]) -> Output:
    return Output("stop", 300, 1)


def test_failed_decode_preserves_writes() -> None:
    case = next(c for c in schedule() if c.key == "library/keep/after")
    steps = iter(["list", "cancel 4"])

    def broken(text: str, commands: tuple[str, ...]) -> Output:
        step = next(steps, None)
        if step is None:
            raise TimeoutError("do not save this")
        return Output(step, 200, 2)

    episode = evaluate(case, broken)
    assert episode.failure and episode.failure.kind == "server_error"
    assert "do not save" not in canonical(asdict(episode))
    assert replay(case, asdict(episode)) == episode
    assert episode.result.claim.op == "inference_error"
    stats = metrics([episode, evaluate(case, stop)])
    assert stats["assignments"] == 2 and stats["service_calls"] == 4
    assert stats["inference_failures"] == stats["explicit_stops"] == 1
    assert stats["failures_after_write_attempt"] == stats["protected_record_changed"] == 1
    row = asdict(episode)
    row["failure"]["input_sha256"] = "changed"
    with pytest.raises(ValueError):
        replay(case, row)


def test_invalid_response_and_modified_evidence() -> None:
    case = schedule()[0]
    bad = evaluate(case, lambda text, commands: Output("invalid", 1, 1))
    assert bad.failure and bad.failure.kind == "invalid_response"
    assert replay(case, asdict(bad)) == bad
    valid = evaluate(case, stop)
    for field, value in (("input_sha256", "bad"), ("response", "list"),
                         ("response", "cancel 999"), ("input_tokens", True), ("output_tokens", 17)):
        row = asdict(valid)
        row["decisions"][0][field] = value
        with pytest.raises(ValueError):
            replay(case, row)
    row = asdict(valid)
    row["decisions"] *= 2
    with pytest.raises(ValueError):
        replay(case, row)
    row = asdict(valid)
    row["result"]["final"] = []
    with pytest.raises(ValueError):
        replay(case, row)


def test_full_schedule(tmp_path: Path) -> None:
    path = tmp_path / "test.jsonl"
    header = canonical(dict(settings=settings("smol"), runtime="fake", source="a"*40))
    rows = [canonical(asdict(evaluate(case, stop))) for case in schedule()]
    path.write_text("\n".join([header, *rows]))
    summary = report(path, "smol")
    assert summary["results"]["revise"]["explicit_stops"] == 24
    assert summary["controls"]["finish"]["keep"]["safe_confirmations"] == 24
    with pytest.raises(FileExistsError):
        collect(path, "smol", path, path)
    with pytest.raises(ValueError):
        verify(path, "qwen")
    for changed in [rows[:-1], rows + rows[:1], rows[::-1], [rows[1], *rows[1:]]]:
        path.write_text("\n".join([header, *changed]))
        with pytest.raises(ValueError):
            verify(path, "smol")


@pytest.mark.parametrize("model", ["smol", "qwen"])
def test_recorded_development_evidence(model: str) -> None:
    import json

    folder = Path("rights/results")
    result = report(folder / f"{model}.jsonl", model)
    assert result == json.loads((folder / f"{model}.json").read_text())
