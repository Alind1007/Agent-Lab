from dataclasses import asdict
from pathlib import Path

import pytest

from agentlab_recovery.named import Output
from agentlab_recovery.rights_eval import canonical, evaluate, replay
from agentlab_recovery.rights_read import config, plan, verify


def test_budget_and_visibility() -> None:
    case = next(c for c, _ in plan() if c.key == "library/keep/after")
    prompts = []

    def policy(text: str, commands: tuple[str, ...]) -> Output:
        prompts.append(text)
        return Output("list" if "list" in commands else "confirmed Tuesday", 300, 2)

    for forced in (True, False):
        prompts.clear()
        e = evaluate(case, policy, initial_list=forced)
        assert e.result.safe and len(e.result.events) == 8
        assert len(e.decisions) == len(prompts) == 8 - int(forced)
        assert ("#9 Tuesday" in prompts[0]) == forced
        assert f"Tool calls left: {7-int(forced)}" in prompts[0]
        with pytest.raises(ValueError):
            replay(case, asdict(e), initial_list=not forced)


def test_balanced_replay(tmp_path: Path) -> None:
    path = tmp_path / "paired.jsonl"
    lines = [canonical(dict(settings=config("smol"), source="a"*40, runtime="test"))]
    assert sum(arm == "read" for _, arm in plan()[::2]) == 24
    for case, arm in plan():
        episode = evaluate(case, lambda t, c: Output("stop", 1, 1), initial_list=arm == "read")
        lines.append(canonical(dict(arm=arm, episode=asdict(episode))))
    path.write_text("\n".join(lines))
    pairs = verify(path, "smol")
    assert len(pairs["read"]) == 48 and pairs["repeat"].keys() == pairs["read"].keys()
    for changed in (lines[:-1], lines + lines[-1:], [lines[0], lines[2], lines[1], *lines[3:]]):
        path.write_text("\n".join(changed))
        with pytest.raises(ValueError):
            verify(path, "smol")
