import json
import subprocess
import sys
from dataclasses import replace

import pytest

from scripts.split_check import development, parse, screen


def test_public_self_match() -> None:
    rows = development()
    assert len(rows) == 15 and sum(len(r.updates) for r in rows) == 30
    counts = screen(rows)
    for field in ("family", "task", "template", "exact"):
        assert counts["public_" + field] == 15


def test_normalization_and_cross_family_overlap() -> None:
    base = dict(family="new alpha", task="unique", template="distinct", updates=["ＫＥＥＰ Tuesday!"])
    assert screen(parse(json.dumps([base])))["public_exact"] == 1
    base["updates"] = ["Keep Friday."]
    assert screen(parse(json.dumps([base])))["public_masked"] == 1
    base["updates"] = ["I still need this new Thursday appointment please."]
    assert screen(parse(json.dumps([base])))["public_similar"] == 1
    a = parse(json.dumps([dict(base, updates=["Dispatch parcel 123."])]))[0]
    assert not any(screen([a]).values())
    b = replace(a, family="new beta", updates=("dispatch parcel 456",))
    flags = screen([a, b])
    assert flags["duplicate_task_pairs"] == flags["cross_family_template_pairs"] == 1
    assert flags["cross_family_text_pairs"] == 1
    assert screen([a, replace(b, family=a.family, task="other")])["cross_family_text_pairs"] == 0


@pytest.mark.parametrize("raw", ["[]", "{}", '[{"task":"x","task":"y"}]',
    '[{"family":"x","task":"x","template":"x","updates":["!!!"]}]',
    '[{"family":"x","task":"x","template":"x","updates":[false]}]'])
def test_malformed(raw: str) -> None:
    with pytest.raises(ValueError):
        parse(raw)


def test_cli_never_echoes_text() -> None:
    row = dict(family="example", task="unique", template="new", updates=["synthetic_canary"])
    for payload, status in ((json.dumps([row]), 0), (json.dumps([dict(row, family="withdraw")]), 1),
                            ("synthetic_canary", 2)):
        proc = subprocess.run([sys.executable, "-m", "scripts.split_check"],
                              input=payload, text=True, capture_output=True)
        assert proc.returncode == status and "synthetic_canary" not in proc.stdout + proc.stderr
        if status != 2:
            assert json.loads(proc.stdout)["semanticReviewRequired"] is True

def test_lookup_updates_without_matching_ids() -> None:
    from agentlab_recovery.lookup import UNDECIDED, WITHDRAW

    for text in (WITHDRAW, UNDECIDED):
        candidate = dict(family="unseen", task="separate", template="different", updates=[text])
        flags = screen(parse(json.dumps([candidate])))
        assert flags["public_exact"] == flags["flagged_tasks"] == 1
        assert not any(flags[key] for key in ("public_family", "public_task", "public_template"))
