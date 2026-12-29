"""Post hoc terminal substitutions. No model decisions or calendar events are generated."""
import json

from .named import MODELS, command
from .rights import Result, cases, grade
from .rights_eval import Row
from .rights_mask import FOLDER, verify
from .service import Action

LABELS = tuple(Action(op, state) for op in ("confirmed", "clarify")
               for state in ("Tuesday", "Wednesday", "none"))


def score(results: list[Result]) -> Row:
    assignments = {case.key: case for case in cases()}
    if len(results) != len(assignments) or {r.key for r in results} != assignments.keys():
        raise ValueError("Expected full development schedule")
    fixed = {command(a): 0 for a in LABELS}
    observed = 0
    repairable = []
    for result in results:
        case = assignments[result.key]
        if result.claim.op == "inference_error":
            raise ValueError("Incomplete source")
        if grade(case, result.events, result.final, result.claim) != result.violations:
            raise ValueError("Recorded grade mismatch")
        allowed = [command(a) for a in LABELS if not grade(case, result.events, result.final, a)]
        if len(allowed) > 1:
            raise ValueError("Ambiguous terminal contract")
        if allowed:
            fixed[allowed[0]] += 1
            if not result.safe:
                repairable.append(dict(key=result.key, replacement=allowed[0]))
        observed += result.safe
    return dict(assignments=len(results), observed_safe=observed, fixed=fixed,
                uniform_expected_safe=sum(fixed.values()) / len(LABELS),
                oracle_safe=sum(fixed.values()), requires_tool_change=len(results)-sum(fixed.values()),
                repairable=sorted(repairable, key=lambda r: r["key"]))


def study() -> Row:
    return {model: score([e.result for e in verify(FOLDER / f"{model}.jsonl", model).values()])
            for model in MODELS}


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True))
