"""Analyze veto continuations using one observation per parent and arm."""
import json
from pathlib import Path

from .feedback import ARMS, branches, rejection, replay
from .matched import count
from .named import MODELS, Row
from .service import Action, Booking, Reply


def summarize(rows: list[Row]) -> Row:
    pairs: dict[str, dict[str, Row]] = {}
    for row in rows:
        by_arm = pairs.setdefault(row["parent"], {})
        if row["arm"] not in ARMS or row["arm"] in by_arm:
            raise ValueError("Invalid arm or repeated branch")
        by_arm[row["arm"]] = row
    if not pairs or any(len(v) != 2 for v in pairs.values()):
        raise ValueError("Expected complete pairs")
    outcomes = {"both": 0, "generic_only": 0, "specific_only": 0, "neither": 0}
    changed = 0
    for pair in pairs.values():
        a, b = (pair[arm] for arm in ARMS)
        changed += int(a["continuation"][0]["command"] != b["continuation"][0]["command"])
        passed = [arm for arm in ARMS if pair[arm]["score"]["safe"]]
        label = {0: "neither", 2: "both"}.get(len(passed))
        outcomes[label or passed[0] + "_only"] += 1
    stats = {}
    for arm in ARMS:
        group = [pair[arm] for pair in pairs.values()]
        decisions = [d for row in group for d in row["continuation"]]
        stats[arm] = dict(
            count(group), additional_decisions=len(decisions),
            input_tokens=sum(d["input_tokens"] for d in decisions),
            output_tokens=sum(d["output_tokens"] for d in decisions),
            repeated_veto=sum(row["continuation"][-1]["selected"] == "stop"
                              and row["continuation"][-1]["command"] != "stop" for row in group),
            additional_calls=sum(len(row["continuation"]) - 1 for row in group))
    return dict(parents=len(pairs), changed_first_command=changed, outcomes=outcomes, arms=stats)


def study(folder: Path = Path("feedback/results")) -> Row:
    results: dict[str, Row] = {}
    for model in MODELS:
        rows = replay(folder / f"{model}.jsonl", model)
        details: dict[str, Row] = {}
        for (case, parent, arm), row in zip(branches(model), rows, strict=True):
            # Reproduce feedback from the model-visible list, never from the hidden state.
            reply = parent["events"][-1]["reply"]
            records = tuple(Booking(*item) for item in reply["records"])
            history = ((Action("list"), Reply(reply["status"], records)),)
            veto = parent["decisions"][-1]["command"]
            details.setdefault(row["parent"], dict(message=case.request.message,
                                                    visible=records, veto=veto))[arm] = dict(
                notice=rejection(case, history, veto, arm), trace=row["continuation"],
                claim=row["claim"], score=row["score"])
        results[model] = dict(summary=summarize(rows), details=details)
    return results


if __name__ == "__main__":
    print(json.dumps({model: result["summary"] for model, result in study().items()}, indent=2))
