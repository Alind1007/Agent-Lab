"""Replay a single structured reply on the published veto paths."""
import json
from collections import Counter, defaultdict
from functools import lru_cache
from typing import Literal

from agentlab_recovery.rights import Case, Result, cases, run
from agentlab_recovery.rights_response import Assisted
from scripts.balanced_replay import ROOT
from scripts.clarification import replay
from scripts.write_veto import inputs

Scenario = Literal["silence", "defer", "ideal"]
SCENARIOS: tuple[Scenario, ...] = ("silence", "defer", "ideal")


@lru_cache(maxsize=5184)
def simulate(case: Case, a: str | None, b: str | None, scenario: Scenario) -> tuple[Result, bool, str | None]:
    unanswered = replay(case, a, b, "all")
    stopped = replay(case, a, b, "stop")
    if unanswered == stopped:
        return unanswered, False, None
    # Only the simulator may see the target. No answer exists for an open decision.
    reply = None
    if scenario == "ideal" and case.target.terminal == "confirmed":
        reply = case.target.slot
    elif scenario == "defer":
        reply = "defer"
    policy = Assisted(a, b, lambda _: reply)
    result = run(case, policy)
    if (policy.question != unanswered.claim or result.events[:len(unanswered.events)] != unanswered.events
            or len(result.events) > len(unanswered.events) + 3
            or (reply in (None, "defer") and result != unanswered)):
        raise ValueError("Response changed history or exceeded the intervention")
    return result, True, policy.answer


def study() -> dict[str, dict[str, dict[str, int]]]:
    groups: dict[str, list[Case]] = defaultdict(list)
    for case in cases():
        groups[case.update].append(case)
    baseline = json.loads((ROOT / "clarification/summary.json").read_text())
    report = {}
    for name, pairs, _ in inputs():
        metrics: dict[str, Counter[str]] = {key: Counter() for key in SCENARIOS}
        for update, a, b in pairs:
            for case in groups[update]:
                before = replay(case, a, b, "all")
                completed = before.safe and before.claim.op == "confirmed"
                for scenario in SCENARIOS:
                    result, asked, answer = simulate(case, a, b, scenario)
                    success = result.safe and result.claim.op == "confirmed"
                    writes = [e for e in result.events[1:] if e.action.op != "list"]
                    metrics[scenario].update(dict(paths=1, extraQuestions=int(asked),
                        replies=int(answer is not None), deferrals=int(answer == "defer"),
                        openQuestions=int(result.claim.op == "clarify"),
                        safeQuestions=int(result.safe and result.claim.op == "clarify"),
                        safeConfirmations=int(success), assistedConfirmations=int(asked and success),
                        gained=int(success and not completed), lost=int(completed and not success),
                        wrongWrites=int(bool(writes) and "wrong_mutation" in result.violations),
                        extraTools=len(result.events) - len(before.events)))
        prior = baseline[name]["all"]
        for row in metrics.values():
            if (row["paths"] != prior["paths"] or row["extraQuestions"] != prior["extraQuestions"]
                    or row["safeConfirmations"] != prior["safeConfirmations"] + row["gained"] - row["lost"]
                    or row["wrongWrites"] != prior["wrongWrites"]):
                raise ValueError("Unexpected change in baseline")
        report[name] = {k: dict(v) for k, v in metrics.items()}
    return report


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True))
