from itertools import product

from agentlab_recovery.rights import cases
from agentlab_recovery.rights_intent import LABELS, execute
from scripts.clarification import RULES, replay


def test_all_questions_against_single_plan_oracle() -> None:
    labels = [*LABELS, None]
    for case in cases():
        plans = {label: execute(case, label) for label in labels}
        for a, b in product(labels, repeat=2):
            base = plans[a]
            other = plans[b]
            writes = [e.action for e in base.events[1:] if e.action.op != "list"]
            alternative = [e.action for e in other.events[1:] if e.action.op != "list"]
            for rule in RULES:
                result = replay(case, a, b, rule)
                if not writes or writes == alternative:
                    assert result == base
                elif b is None or rule == "stop" or (rule == "selective" and other.claim.op != "clarify"):
                    assert result.claim.op == "stop" and not result.safe
                else:
                    assert result == plans["uncertain"]
                    assert result.safe == (case.target.terminal == "clarify")


def test_saved_permission_and_unchanged_request() -> None:
    for case in cases():
        if case.intent in ("permission", "keep") and case.key.endswith("/after"):
            result = replay(case, "withdraw", "permission", "selective")
            assert result.claim.op == "clarify" and result.claim.slot == "Tuesday"
            assert result.safe == (case.intent == "permission")
