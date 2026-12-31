from itertools import product

from agentlab_recovery.rights import cases
from agentlab_recovery.rights_intent import LABELS, execute
from scripts.response_scope import filtered
from scripts.response_stress import exposure


def test_filter_matches_independent_single_plan_outcomes() -> None:
    rejected_correct = allowed_wrong = 0
    for case in cases():
        plans = {label: execute(case, label) for label in LABELS}
        for a, b in product(LABELS, repeat=2):
            item = exposure(case, a, b)
            if item is None:
                continue
            # For these scripted plans, only a confirmation endorses a final state.
            endorsed = {plans[name].claim.slot for name in (a, b) if plans[name].claim.op == "confirmed"}
            for answer, before in (*item.mistakes, (case.target.slot, item.ideal)):
                result, admitted = filtered(item, answer, before)
                assert admitted == (answer in endorsed)
                if admitted:
                    assert result == before
                    allowed_wrong += int("wrong_mutation" in result.violations)
                else:
                    assert result.claim.op == "stop"
                    assert result.events == item.silent.events
                    rejected_correct += int(answer == case.target.slot)
    assert rejected_correct and allowed_wrong


def test_agreement_with_one_plan_can_still_cancel() -> None:
    case = next(c for c in cases() if c.key == "repair/keep/after")
    item = exposure(case, "withdraw", "uncertain")
    assert item is not None
    correct, accepted = filtered(item, "Tuesday", item.ideal)
    assert not accepted and correct.claim.op == "stop"
    result, accepted = filtered(item, "none", dict(item.mistakes)["none"])
    assert accepted and result.events[-2].action.op == "cancel"
    assert "wrong_mutation" in result.violations
