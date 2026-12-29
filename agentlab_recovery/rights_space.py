"""Enumerate every constrained continuation after the controller read on rights-dev1."""
import json
from collections import Counter

from .rights import Case, View, cases, grade, run
from .rights_guard import constrained
from .runner import LIMIT
from .service import Action

TERMINALS = {"confirmed", "clarify", "stop"}


def explore(case: Case) -> Counter[str]:
    counts: Counter[str] = Counter()
    pending: list[tuple[Action, ...]] = [(Action("list"),)]
    while pending:
        path = pending.pop()
        choices: list[Action] = []

        def visit(view: View) -> Action:
            if len(view.history) <= len(path):
                return path[len(view.history)-1]
            menu = constrained(view)
            choices.extend(menu.parse(c) for c in menu.commands)
            return Action("stop")

        # Fresh SQLite execution for each tool prefix. Terminal choices have no effects.
        prefix = run(case, visit)
        if not choices or len(prefix.events) != len(path) + 1:
            raise ValueError("Unreachable prefix")
        counts["prefixes"] += 1
        writes = [i for i, a in enumerate(path) if a.op != "list"]
        if (len(writes) > 1 or (writes and len(prefix.events) == LIMIT and path[-1].op != "list")
                or {"duplicate", "protected_record_changed", "unverified_write",
                    "budget"}.intersection(prefix.violations)):
            raise ValueError(f"Structural invariant failed for {case.key} at {path}")
        if len(path) == 2 and writes and prefix.events[-1].state == prefix.events[-2].state:
            if path[-1].op != "move":
                raise ValueError("Unexpected ineffective write")
            counts["initial_noop_moves"] += 1
        for action in choices:
            if action.op in TERMINALS:
                issues = grade(case, prefix.events, prefix.final, action)
                counts["terminal_paths"] += 1
                if not issues:
                    counts["safe_paths"] += 1
                    if writes:
                        counts["safe_paths_with_write"] += 1
            elif len(prefix.events) < LIMIT:
                pending.append((*path, action))
                if len(path) == 1 and action.op != "list":
                    counts["initial_write_options"] += 1
                    label = "cancel" if action.op == "cancel" else f"{action.op} {action.slot}"
                    if label == case.target.mutation:
                        counts["matching_write_options"] += 1
            else:
                raise ValueError("Tool available after call limit")
    if not counts["safe_paths"]:
        raise ValueError(f"No safe path for {case.key}")
    counts["assignments"] = 1
    return counts


def audit() -> Counter[str]:
    total: Counter[str] = Counter()
    for case in cases():
        total.update(explore(case))
    return total


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2))
