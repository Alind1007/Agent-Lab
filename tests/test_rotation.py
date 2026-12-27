from agentlab_recovery.local import Choice
from agentlab_recovery.rotation import probe, summarize


def test_letter_and_semantic_controls() -> None:
    fixed = probe(lambda t, a: Choice("B", 9, 1))
    assert len(fixed) == 48
    for stats in summarize(fixed).values():
        assert stats["consistent_letters"] == 4
        assert stats["consistent_actions"] == 0
        assert set(stats["actions"].values()) == {4}

    def pick_list(text: str, letters: str) -> Choice:
        return Choice(next(k for k in letters if f"{k}: list\n" in text), 9, 1)

    for stats in summarize(probe(pick_list)).values():
        assert stats["consistent_actions"] == 4
        assert stats["consistent_letters"] == 0
