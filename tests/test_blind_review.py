import csv
import json
from collections import Counter
from pathlib import Path

import pytest

from scripts.blind_review import FIELDS, HEADER, Item, export, packet, read, report
from scripts.response_coverage import family_map


@pytest.fixture(scope="module")
def items() -> dict[str, Item]:
    return packet()


def test_sample(items: dict[str, Item]) -> None:
    families = family_map()
    strata = Counter((row.model, families[row.case.key.split("/")[0]], *row.case.key.split("/")[1:])
                     for row in items.values())
    assert len(strata) == len({r.case.key for r in items.values()}) == 48
    assert set(strata.values()) == {1}
    assert packet() == items


def test_packet(tmp_path: Path, items: dict[str, Item]) -> None:
    dest = tmp_path / "review"
    export(dest, items)
    with pytest.raises(FileExistsError):
        export(dest, items)
    assert sorted(p.name for p in dest.iterdir()) == ["ratings-a.csv", "ratings-b.csv", "traces.json"]
    text = (dest / "traces.json").read_text()
    assert all(word not in text for word in ("qwen", "smol", "violations", "target", "intent", "safe"))
    for row in json.loads(text):
        assert set(row) == {"item", "request", "update", "initial", "events", "response", "final"}
        assert row["events"][-1]["committed"] == row["final"]
    with pytest.raises(ValueError):
        read(dest / "ratings-a.csv", items)


def test_synthetic_ratings(tmp_path: Path, items: dict[str, Item]) -> None:
    path = tmp_path / "test.csv"
    rows = [[name, *(str(int(item.key()[field])) for field in FIELDS)] for name, item in items.items()]

    def write(data: list[list[str]]) -> None:
        with path.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADER)
            writer.writerows(data)

    write(rows[::-1])
    first = read(path, items)
    rows[0][-1] = str(1 - int(rows[0][-1]))
    write(rows)
    result = report(items, first, read(path, items))
    assert result["needsReview"] == [rows[0][0]]
    for invalid in (rows[1:], rows + [rows[0]], [["unknown", "1", "0", "1"], *rows[1:]],
                    [[rows[0][0], "2", "0", "1"], *rows[1:]]):
        write(invalid)
        with pytest.raises(ValueError):
            read(path, items)
