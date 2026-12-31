import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from agentlab_recovery.local import MODEL, REVISION, SHA256, Choice
from agentlab_recovery.pilot import schedule, trial
from agentlab_recovery.report import analyze, unresolved_success, write_report


def test_contrasts_and_quantities() -> None:
    rows: list[dict[str, Any]] = []
    for case in schedule():
        row = trial(case, lambda t, a: Choice("D", 10, 1))
        row["elapsed_ms"] = 17 if case.goal == "Tuesday" else 21
        rows.append(row)
    report = analyze(rows)
    assert report["guarded"]["total"]["safe"] == 24
    assert report["guarded"]["total"]["corrections"] > 0
    plain = report["plain"]
    assert plain["total"]["safe"] == 8
    assert plain["total"]["input_tokens"] == 240
    assert plain["total"]["median_ms"] == 19
    assert plain["interaction_pp"] == {"before": 100, "after": 0}
    assert sum(unresolved_success(r) for r in rows if r["policy"] == "plain") == 4
    with pytest.raises(ValueError):
        analyze(rows[1:])


def test_report_validates_metadata_and_escapes_embedded_text(tmp_path: Path) -> None:
    metadata = dict(model=MODEL, revision=REVISION, sha256=SHA256,
                    manifest=hashlib.sha256(Path("pilot/dev.json").read_bytes()).hexdigest(),
                    temperature=0, seed=42, threads=2, context=2048, source="</script>")
    path = tmp_path / "run.json"
    path.write_text(json.dumps(metadata))
    with (tmp_path / "episodes.jsonl").open("w") as stream:
        for case in schedule():
            row = trial(case, lambda text, letters: Choice("B", 12, 1))
            row["elapsed_ms"] = 10
            print(json.dumps(row), file=stream)
    write_report(tmp_path, tmp_path)
    assert (tmp_path / "index.html").read_text(encoding="utf-8").count("</script>") == 1
    assert json.loads((tmp_path / "summary.json").read_text())["plain"]["total"]["stopped"] == 24
    path.write_text("{}")
    with pytest.raises(ValueError, match="metadata"):
        write_report(tmp_path, tmp_path)
