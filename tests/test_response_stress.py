from itertools import product

from agentlab_recovery.rights import cases
from agentlab_recovery.rights_intent import LABELS
from scripts.response_stress import CHOICES, exposure, measure


def test_mistakes_by_initial_state() -> None:
    seen = set()
    for case in cases():
        for a, b in product(LABELS, repeat=2):
            row = exposure(case, a, b)
            if row is None:
                continue
            assert case.target.terminal == "confirmed"
            assert {x for x, _ in row.mistakes} == set(CHOICES) - {case.target.slot}
            saved = not case.key.endswith("/before")
            for choice, result in row.mistakes:
                seen.add((saved, choice))
                extra = result.events[len(row.silent.events):]
                assert extra[0].action.op == "list"
                if saved and choice == "Wednesday":
                    assert result.claim.op == "stop" and result.final == row.silent.final
                elif choice == ("Tuesday" if saved else "none"):
                    assert result.claim.op == "confirmed" and result.final == row.silent.final
                else:
                    assert len(extra) == 3 and extra[-1].action.op == "list"
                    assert extra[1].action.op == ("cancel" if saved else "book")
                    assert "wrong_mutation" in result.violations
            totals = measure([row])
            assert totals["trials"] == totals["refusals"] + totals["mismatchedConfirmations"] == 2
            assert totals["wrongWrites"] + totals["mismatchWithoutWrite"] == totals["mismatchedConfirmations"]
    assert seen == set(product((False, True), CHOICES))
