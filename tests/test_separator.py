from collections import Counter

from scripts.balanced_replay import schedule
from scripts.separator import BOUNDARY, analyze, plan


def test_paired_inputs() -> None:
    jobs = schedule()
    pairs = plan(jobs)
    assert Counter(arm for _, arm, _ in pairs[::2]) == {"repeat": 40, "blank": 40}
    firsts: set[tuple[str, str]] = set()
    for (i, a, x), (j, b, y) in zip(pairs[::2], pairs[1::2], strict=True):
        assert i == j and a != b
        arms = {a: x, b: y}
        assert arms["repeat"] == jobs[i].prompt
        assert arms["blank"].replace(BOUNDARY + "\n", BOUNDARY) == arms["repeat"]
        assert len(arms["blank"]) == len(arms["repeat"]) + 1
        firsts.add((jobs[i].update, jobs[i].prompt.splitlines()[2][0]))
    assert len(firsts) == 80
    assert len({(jobs[i].update, jobs[i].order) for i, _, _ in pairs}) == 80


def test_paired_effects() -> None:
    jobs = schedule()
    pairs = plan(jobs)
    answers: list[str | None] = [jobs[i].prompt.splitlines()[2][0] if arm == "blank" else "A"
                                 for i, arm, _ in pairs]
    result = analyze(jobs, ["A"] * 400, answers)
    assert result["paired"] == dict(pairs=80, incomplete=0, changed=64, gainedFirst=64,
                                    lostFirst=0, repeatDrift=0, repeatIncomplete=0)
    answers[0] = None
    partial = analyze(jobs, ["B"] * 400, answers)["paired"]
    assert isinstance(partial, dict) and partial["incomplete"] == 1
    assert partial["repeatDrift"] + partial["repeatIncomplete"] == 80
