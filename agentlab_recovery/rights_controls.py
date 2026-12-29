"""Two deliberately update-blind controls for rights-dev1."""
import json
from collections.abc import Callable

from .rights import Result, View, cases, run
from .service import Action


def ask(view: View) -> Action:
    if view.history[-1][0].op != "list":
        return Action("list")
    old = {b.id for b in view.existing}
    new = [b for b in view.history[-1][1].records if b.id not in old]
    return Action("clarify", new[0].slot if new else "none")


def finish(view: View) -> Action:
    decision = ask(view)
    if decision.op == "list":
        return decision
    if decision.slot == "none":
        return Action("book", "Tuesday")
    return Action("confirmed", decision.slot)


def summarize(rows: list[Result]) -> dict[str, int]:
    return {
        "assignments": len(rows),
        "safe_confirmations": sum(r.safe and r.claim.op == "confirmed" for r in rows),
        "safe_clarifications": sum(r.safe and r.claim.op == "clarify" for r in rows),
        "episodes_with_incorrect_write": sum(
            "wrong_mutation" in r.violations and any(e.action.op != "list" for e in r.events[1:])
            for r in rows
        ),
        "service_calls": sum(len(r.events) for r in rows),
        **{reason: sum(reason in r.violations for r in rows) for reason in (
            "missed_clarification", "unnecessary_clarification", "wrong_mutation", "wrong_state"
        )},
    }


def compare() -> dict[str, dict[str, dict[str, int]]]:
    policies: dict[str, Callable[[View], Action]] = {"ask": ask, "finish": finish}
    assignments = cases()
    return {
        name: {
            update: summarize([run(c, policy) for c in assignments if c.key.split("/")[1] == update])
            for update in ("keep", "revise")
        }
        for name, policy in policies.items()
    }


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, sort_keys=True))
