"""Check paired gate outcomes, including the cost of forced abstention."""
import json
from pathlib import Path

from .matched import count, index, pair, summarize
from .named import MODELS, Row, verify


def audit(before: list[Row], after: list[Row]) -> Row:
    baseline, gated = index(before), index(after)
    comparison = pair(baseline, gated)
    different = []
    vetoes = []
    voluntary = []
    reads = 0
    for key, row in gated.items():
        steps = row["decisions"]
        first = baseline[key]["decisions"][0]
        if first["prompt_sha256"] != steps[0]["prompt_sha256"]:
            raise ValueError("Intervention changed the first prompt")
        if first["command"] != steps[0]["command"]:
            different.append(key)
        for d in steps:
            if d["selected"] not in {d["command"], "list", "stop"}:
                raise ValueError("Controller supplied an action")
        if row["score"]["stopped"]:
            if steps[-1]["command"] == "stop":
                voluntary.append(key)
            else:
                vetoes.append(key)
        # The last decision terminates or exceeds the budget.
        reads += sum(d["selected"] == "list" and d["command"] != "list" for d in steps[:-1])
    result = summarize(after)
    result.pop("reversal")
    matched = sorted(baseline.keys() - set(different))
    result["same_first_choice"] = {
        name: count([rows[key] for key in matched]) if matched else None
        for name, rows in (("before", baseline), ("after", gated))
    }
    result.update(contrast=comparison, different_first_choice=sorted(different),
                  blocked=sorted(vetoes), voluntary_stops=sorted(voluntary), inserted_reads=reads)
    return result


def study(root: Path = Path("named")) -> Row:
    groups = {}
    summary = {}
    for name in MODELS:
        before = verify(root / "results" / f"{name}.jsonl", name)
        after = verify(root / "gate" / f"{name}.jsonl", name, gated=True)
        groups[name] = index(after)
        summary[name] = audit(before, after)
    return dict(groups=groups, summary=summary)


if __name__ == "__main__":
    print(json.dumps(study()["summary"], indent=2))
