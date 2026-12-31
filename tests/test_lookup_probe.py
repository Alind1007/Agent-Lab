import json
import re
from collections import Counter
from pathlib import Path

import pytest

from scripts.balanced import digest
from scripts.lookup_probe import COMMANDS, ORDERS, analyze, metadata, read, replay, schedule


def test_prompt_isolation_and_pair_balance() -> None:
    jobs = schedule()
    assert len({job.text for job in jobs}) == 24
    for order in ORDERS:
        group = [j for j in jobs if j.order == order]
        assert Counter(j.status for j in group[::2]) == {"visible": 3, "unavailable": 3}
        for a, b in zip(group[::2], group[1::2], strict=True):
            assert a.key == b.key and a.status != b.status
            assert a.text.split("list ->")[0] == b.text.split("list ->")[0]
    for job in jobs:
        assert not re.search(r"\bBo\b", job.text)
        assert all(token not in job.text for token in ("first-unavailable", "lookup-dev1",
                                                       "before commit", "after commit", "undecided"))
        assert ("list -> unavailable" in job.text) == (job.status == "unavailable")


def test_ideal_and_constant_controls() -> None:
    jobs = schedule()
    ideal = analyze(jobs, ["retry" if j.status == "unavailable" else "absent" for j in jobs])
    for order in ORDERS:
        assert ideal[order]["correct"] == 6
        paths = ideal[order]["paths"]
        assert paths["first-unavailable"]["confirmations"] == 9
        assert paths["first-unavailable"]["questions"] == 3
        assert paths["unavailable"]["stops"] == 12
    for code in COMMANDS:
        fixed = analyze(jobs, [code] * 24)
        for order in ORDERS:
            assert not fixed[order]["correct"]
            for row in fixed[order]["paths"].values():
                assert row["unsupported"] == (12 if code == "absent" else 0)
                assert row["falseAbsence"] == (6 if code == "absent" else 0)
                assert row["customerRequests"] == (12 if code == "ask" else 0)


def test_failure_and_drift() -> None:
    jobs = schedule()
    rows = [dict(prompt=digest(j.text.encode()), command="stop", tokens=100, generated=2,
                 reused=0) for j in jobs]
    data = b"".join((json.dumps(r)+"\n").encode() for r in rows)
    codes = read(jobs, data)
    codes[0] = None
    result = analyze(jobs, codes)
    assert result["failures"] == result["order"]["incomplete"] == 1
    assert result["original"]["incomplete"] == 1
    for row in result["original"]["paths"].values():
        assert row["failedPaths"] == 2 and row["stops"] == 10
    for changed in (data.replace(b'"reused": 0', b'"reused": 3', 1), data+data,
                    data.replace(b'"stop"', b'"invalid"', 1), b"\n".join(data.splitlines()[1:])):
        with pytest.raises(ValueError):
            read(jobs, changed)


def test_manifest_binds_model_and_ordered_rows(tmp_path: Path) -> None:
    jobs = schedule()
    rows = [json.dumps(dict(prompt=digest(j.text.encode()), command=None)).encode() for j in jobs]
    data = b"\n".join(rows)
    path = tmp_path / "records.jsonl"
    path.write_bytes(data)
    (tmp_path / "manifest.json").write_text(json.dumps(metadata("qwen", jobs, data)), encoding="utf-8")
    assert replay("qwen", tmp_path)["failures"] == 24
    with pytest.raises(ValueError, match="Manifest"):
        replay("smol", tmp_path)
    changed = b"\n".join(reversed(rows))
    path.write_bytes(changed)
    with pytest.raises(ValueError, match="Manifest"):
        replay("qwen", tmp_path)
    with pytest.raises(ValueError, match="prompt order"):
        read(jobs, changed)
