import json
import subprocess
import sys
from dataclasses import replace

import pytest

from scripts.split_check import development, parse, screen


def test_public_self_match() -> None:
    rows = development()
    assert len(rows) == 16 and sum(len(r.updates) for r in rows) == 32
    counts = screen(rows)
    for field in ("family", "task", "template", "exact"):
        assert counts["public_" + field] == 16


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


def test_partitions_privacy_and_status() -> None:
    a = dict(family="alpha", task="dispatch", template="parcel", updates=["synthetic_canary 17"])
    b = dict(family="beta", task="return", template="label", updates=["Print a label"])
    for other, status, cross in [
        ([b], 0, 0),
        ([dict(b, family="Ａlpha")], 1, 1),
        ([dict(b, updates=["Keep Monday"])], 1, 0),
        ([b, b], 1, 0),
        ([], 2, 0),
    ]:
        raw = json.dumps({"calibration": [a], "held-out": other})
        proc = subprocess.run([sys.executable, "-m", "scripts.split_check", "--partitions"],
                              input=raw, text=True, capture_output=True)
        assert proc.returncode == status
        assert "synthetic_canary" not in proc.stdout + proc.stderr
        if status != 2:
            report = json.loads(proc.stdout)
            assert report["semanticReviewRequired"]
            assert report["cross_split"]["flagged_pairs"] == cross


def test_cross_split_matches_count_once_per_pair() -> None:
    from scripts.split_check import partitions

    a = dict(family="alpha", task="dispatch", template="parcel",
             updates=["Dispatch parcel 17", "Dispatch parcel 18"])
    b = dict(a, updates=["Dispatch parcel 42"])
    c = dict(family="beta", task="gamma", template="delta", updates=["Dispatch parcel 23"])
    report, flagged = partitions(json.dumps({"calibration": [a], "held-out": [b, c]}))
    assert flagged
    assert report["cross_split"] == dict(family=1, task=1, template=1, text=2, flagged_pairs=2)


@pytest.mark.parametrize("raw", ['{"calibration":[]}', '{"calibration":[],"held-out":[]}',
    '{"calibration":null,"held-out":123}', '{"calibration":[],"calibration":[],"held-out":[]}'])
def test_invalid_partitions(raw: str) -> None:
    from scripts.split_check import partitions

    with pytest.raises(ValueError):
        partitions(raw)


def test_dispatch_updates_screened() -> None:
    for text in ("Keep the locker destination unless dispatch places a hold.",
                 "Use the depot instead unless dispatch places a hold."):
        task = dict(family="other", task="other", template="other", updates=[text])
        assert screen(parse(json.dumps([task])))["public_exact"] == 1
