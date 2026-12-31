import csv
from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts.handoff import build, check


@pytest.mark.parametrize("kind", ["review", "demo"])
def test_handoff(kind: str, tmp_path: Path) -> None:
    path = tmp_path / "materials.zip"
    build(kind, path)
    check(kind, path)
    with pytest.raises(FileExistsError):
        build(kind, path)
    with ZipFile(path) as archive:
        names = set(archive.namelist()) - {"LICENSE", "SHA256SUMS", "START.md"}
        if kind == "review":
            assert names == {"review.html", "ratings.csv", "traces.json"}
            for member in names | {"START.md"}:
                text = archive.read(member).decode().lower()
                assert not any(s in text for s in ("qwen", "smol", "violations", "target", "model="))
            assert archive.read("review.html").count(b"<details>") == 48
            sheet = list(csv.reader(archive.read("ratings.csv").decode().splitlines()))
            assert len(sheet) == 49 and all(r[1:] == ["", "", ""] for r in sheet[1:])
        else:
            assert names == {"response.html", "layouts.html"}
    with ZipFile(path, "a") as archive:
        archive.writestr("unexpected.txt", "extra")
    with pytest.raises(ValueError):
        check(kind, path)
