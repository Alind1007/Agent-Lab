import json

import pytest

from scripts.balanced import digest
from scripts.uncached import compare, read


def test_require_no_reuse() -> None:
    def record(reused: int) -> bytes:
        return json.dumps(dict(sha256=digest(b"sample"),
                               result=dict(code="A", reused=reused, fresh=100))).encode()
    assert read(["sample"], record(0)) == ["A"]
    with pytest.raises(ValueError):
        read(["sample"], record(1))
    with pytest.raises(ValueError):
        read(["other"], record(0))
    with pytest.raises(ValueError):
        read(["sample", "extra"], record(0))


def test_cross_run_failures() -> None:
    assert compare(["A", None, "B", "C"], ["B", "D", "B", None]) == dict(
        pairs=4, changed=1, incomplete=2)
