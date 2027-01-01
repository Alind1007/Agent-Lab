import json
import subprocess
import sys
from itertools import product

import pytest

from agentlab_recovery.service import Fault
from scripts.calibration import report


def example(*, overlap: bool = False, split: str = "calibration") -> str:
    tasks = [dict(family=f, task=f, template=f, updates=["canary " + f])
             for f in ("parcel", "lamp", "poster")]
    if overlap:
        tasks[2]["family"] = "parcel"
    observations = [dict(family=f, task=f, system=s, repeat=0, revised=r, fault=t, split=split,
                         safe=f == "lamp" and s == "second" and r and t == Fault.AFTER)
                    for f, s, r, t in product(("parcel", "lamp"), ("first", "second"), (True, False), Fault)]
    return json.dumps({"partitions": {"calibration": tasks[:2], "held-out": tasks[2:]},
                       "contrast": dict(control="first", candidate="second", repeats=1, fault="after"),
                       "observations": observations})


def test_calibration_command() -> None:
    for payload, status in ((example(), 0), (example(overlap=True), 1), (example(split="held-out"), 2),
                            ("canary", 2)):
        p = subprocess.run([sys.executable, "-m", "scripts.calibration"], input=payload,
                           capture_output=True, text=True)
        assert p.returncode == status
        assert all(word not in p.stdout + p.stderr for word in ("canary", "lamp", "parcel", "poster"))
        if status == 0:
            assert json.loads(p.stdout)["calibration"]["mean_pp"] == 50
        elif status == 1:
            assert set(json.loads(p.stdout)) == {"screen"}
        else:
            assert not p.stdout


def test_reject_design_drift() -> None:
    for old, new in [('"repeats": 1', '"repeats": true'), ('"task": "lamp"', '"task": "other"'),
                     ('"safe": false', '"safe": 0'), ('"fault": "after"', '"fault": "clean"'),
                     ('"system": "first"', '"system": "unknown"')]:
        with pytest.raises(ValueError):
            report(example().replace(old, new, 1))


def test_normalized_aliases_cannot_inflate_family_count() -> None:
    data = json.loads(example())
    data["partitions"]["calibration"][1]["template"] = "parcel"
    for row in data["partitions"]["calibration"] + data["observations"]:
        if row["family"] == "lamp":
            row["family"] = "Ｐarcel"
    with pytest.raises(ValueError):
        report(json.dumps(data))
