import json
import re

from scripts.balanced_replay import ROOT
from scripts.response_view import render


def test_offline_paths_match_published_metrics() -> None:
    page = render()
    match = re.search(r'id="records">(.+?)</script>', page)
    assert match and "<" not in match[1] and "https://" not in page
    data = json.loads(match[1])
    summary = json.loads((ROOT / "response/scope/summary.json").read_text())
    assert data.keys() == summary.keys()
    for name, rows in data.items():
        assert len(rows) == summary[name]["eligible"]
        retained = errors = 0
        for row in rows:
            choices = row["replies"]
            assert set(choices) == {"Tuesday", "Wednesday", "none", "silence"}
            assert all(r["status"] == "Open question" and not r["tools"] for r in choices["silence"])
            assert choices[row["goal"]][0]["status"] == "Completed"
            retained += int(choices[row["goal"]][1]["status"] == "Completed")
            errors += sum(pair[1]["status"] == "Wrong write" for pair in choices.values())
        assert retained == summary[name]["retained"] and errors == summary[name]["wrongAfter"]
    assert any(r["key"] == "library/keep/after" for r in data["smol/cached/repeat"])
