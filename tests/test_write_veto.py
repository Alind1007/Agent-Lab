from itertools import product

import pytest

from agentlab_recovery.rights import cases
from agentlab_recovery.rights_intent import LABELS, execute
from agentlab_recovery.rights_veto import paired
from scripts.write_veto import measure, trial


def test_all_action_pairs() -> None:
    # Independent oracle: compare the recovery writes from two unmodified runs.
    for case in cases():
        labels = [*LABELS, None]
        results = {label: execute(case, label) for label in labels}
        writes = {label: [e.action for e in result.events[1:] if e.action.op != "list"]
                  for label, result in results.items()}
        for a, b in product(labels, repeat=2):
            before, after = trial(case, a, b)
            assert before == results[a]
            if writes[a] and writes[a] != writes[b]:
                assert after.claim.op == "stop" and not after.safe
                assert [e.action.op for e in after.events] == ["book", "list"]
                assert after.final == before.events[0].state
            else:
                assert after == before


def test_different_intents_same_action() -> None:
    case = next(c for c in cases() if c.key.endswith("/before") and c.intent == "fallback")
    before, after = trial(case, "fallback", "permission")
    assert before == after and after.safe
    assert after.events[2].action.slot == "Wednesday"
    assert trial(case, "fallback", "keep")[1].claim.op == "stop"


def test_agreement_can_be_wrong() -> None:
    case = next(c for c in cases() if c.key == "repair/keep/after")
    unguarded, agreed = trial(case, "withdraw", "withdraw")
    assert agreed == unguarded and "wrong_mutation" in agreed.violations
    assert trial(case, "withdraw", "keep")[1].claim.op == "stop"
    assert trial(case, "withdraw", None)[1].claim.op == "stop"
    assert trial(case, None, "withdraw")[1].claim.op == "stop"
    with pytest.raises(ValueError):
        paired("keep", "unknown")


def test_controls() -> None:
    updates = sorted({c.update for c in cases()})
    stable = measure([(u, "withdraw", "withdraw") for u in updates])
    assert stable["blocked"] == 0 and stable["wrongAfter"] == 28
    conflict = measure([(u, "withdraw", "keep") for u in updates])
    assert conflict["blockedWrong"] == 28 and conflict["blockedCorrect"] == 4
    assert conflict["safeLost"] == 4 and conflict["wrongAfter"] == 0
