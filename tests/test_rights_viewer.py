from dataclasses import asdict, replace
from pathlib import Path

import pytest

from agentlab_recovery.named import Output
from agentlab_recovery.rights_eval import canonical, evaluate, schedule, settings
from agentlab_recovery.rights_viewer import page, pairing, panel


def test_offline_view(tmp_path: Path) -> None:
    episodes = [evaluate(c, lambda text, commands: Output("stop", 222, 1)) for c in schedule()]
    expected = ("First commands differed on 0/16 comparable timeout pairs. "
                "All commands matched on 24/24 complete keep/revise pairs.")
    assert pairing(episodes) == expected
    for model in ("qwen", "smol"):
        header = dict(runtime="test", source="b"*40, settings=settings(model))
        lines = [canonical(header), *(canonical(asdict(e)) for e in episodes)]
        (tmp_path / f"{model}.jsonl").write_text("\n".join(lines))
    html = page(tmp_path)
    assert html.count("<details>") == 48
    assert html.count("<section>") == 192
    assert html.count(expected) == 2
    assert "<script" not in html and "<!--" not in html
    case = replace(schedule()[0], update="<test>")
    assert "&lt;test&gt;" in panel(case, [episodes[0].result]*4)
    next(e for e in episodes if e.result.key.endswith("/after")).decisions.clear()
    assert "0/15" in pairing(episodes)
    (tmp_path / "smol.jsonl").write_text("\n".join(lines[:-1]))
    with pytest.raises(ValueError):
        page(tmp_path)
