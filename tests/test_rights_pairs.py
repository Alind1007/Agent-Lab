from agentlab_recovery.named import Output
from agentlab_recovery.rights_eval import Episode, evaluate
from agentlab_recovery.rights_pairs import contrast, outcomes
from agentlab_recovery.rights_read import plan


def scripted(key: str, *steps: str, forced: bool = True) -> Episode:
    actions = iter(steps)
    case = next(c for c, _ in plan() if c.key == key)

    def choose(text: str, commands: tuple[str, ...]) -> Output:
        return Output(next(actions, "invalid"), 100, 2)

    return evaluate(case, choose, initial_list=forced)


def test_attribution_and_last_write() -> None:
    key = "library/revise/after"
    valid = scripted(key, "cancel 9", "list", "confirmed none")
    stale = scripted(key, "cancel 9", "list", "book Tuesday", "confirmed none")
    failed = scripted(key, "cancel 9")
    stats = outcomes([valid, stale, failed], True)
    assert stats["model_reads"] == 2 and stats["controller_reads"] == 3
    assert stats["write_attempts"] == 4 and stats["episodes_with_writes"] == 3
    assert stats["checked_after_last_write"] == stats["safe_confirmations"] == 1
    assert stats["failures_after_write_attempt"] == 1
    assert stats["service_calls"] == 12


def test_paired_changes() -> None:
    a, b = "repair/revise/after", "library/keep/after"
    prior = {key: scripted(key, "stop", forced=False) for key in (a, b)}
    repeat = {a: prior[a], b: scripted(b, "list", "confirmed Tuesday", forced=False)}
    read = {a: scripted(a, "clarify Tuesday"), b: scripted(b, "stop")}
    result = contrast(dict(repeat=repeat, read=read), prior, [a, b])
    assert result["transitions"]["either"] == dict(gains=1, losses=1)
    assert result["transitions"]["clarify"] == dict(gains=1, losses=0)
    assert result["transitions"]["confirmed"] == dict(gains=0, losses=1)
    assert result["changed_sequences"] == 1
    assert result["repeat"]["model_reads"] == 1


def test_assignment_card() -> None:
    from agentlab_recovery.rights_read_view import panel

    key = "repair/revise/after"
    case = next(c for c, _ in plan() if c.key == key)
    rows = {"read": scripted(key, "clarify Tuesday"), "repeat": scripted(key, "stop", forced=False)}
    html = panel(case, "smol", rows)
    assert 'class="smol revise after"' in html
    assert html.count("<strong>Controller</strong>") == 1
    assert "<span>Gain</span>" in html and html.count("<section>") == 2
    rows["read"] = scripted(key)
    assert "Inference failure" in panel(case, "smol", rows)
