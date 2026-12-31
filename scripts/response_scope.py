"""Measure the cost of restricting explicit replies to states endorsed by a plan."""
import json
from collections import Counter

from agentlab_recovery.rights import Result, run
from agentlab_recovery.rights_response import Assisted, proposals
from scripts.response_stress import Exposure, paths


def filtered(row: Exposure, choice: str, unrestricted: Result) -> tuple[Result, bool]:
    policy = Assisted(row.first, row.second, lambda _: choice, restrict=True)
    outcome = run(row.case, policy)
    if policy.question != row.silent.claim or policy.origin is None:
        raise ValueError("Changed original question")
    admitted = choice in proposals(policy.origin, row.first, row.second)
    if admitted:
        if outcome != unrestricted:
            raise ValueError("Admitted reply changed behavior")
    elif outcome.events != row.silent.events or outcome.claim.op != "stop":
        raise ValueError("Unsupported reply must stop before further tools")
    return outcome, admitted


def measure(rows: list[Exposure]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for row in rows:
        size = len(row.silent.events)
        correct, allowed = filtered(row, row.case.target.slot, row.ideal)
        if correct.safe != allowed:
            raise ValueError("Unexpected ideal outcome")
        counts.update(dict(eligible=1, retained=int(correct.safe), lost=int(not correct.safe),
                           idealToolsBefore=len(row.ideal.events)-size,
                           idealToolsAfter=len(correct.events)-size))
        exposed = False
        for choice, before in row.mistakes:
            after, admitted = filtered(row, choice, before)
            writes = any(e.action.op != "list" for e in before.events[size:])
            remaining = any(e.action.op != "list" for e in after.events[size:])
            exposed |= remaining
            counts.update(dict(mistakes=1, rejected=int(not admitted),
                wrongBefore=int(writes), wrongAfter=int(remaining), prevented=int(writes and not remaining),
                refusalsBefore=int(before.claim.op == "stop"), refusalsAfter=int(after.claim.op == "stop"),
                mismatchesBefore=int(before.claim.op == "confirmed"), mismatchesAfter=int(after.claim.op == "confirmed"),
                mistakeToolsBefore=len(before.events)-size, mistakeToolsAfter=len(after.events)-size))
        counts["stillExposed"] += int(exposed)
    return dict(counts)


if __name__ == "__main__":
    print(json.dumps({name: measure(rows) for name, rows in paths()}, indent=2, sort_keys=True))
