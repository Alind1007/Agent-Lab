"""Compare terminal questions with the exact same stopped SQLite histories."""
import json
from collections import Counter, defaultdict
from functools import lru_cache

from agentlab_recovery.rights import Case, Result, cases, run
from agentlab_recovery.rights_veto import QuestionRule, paired
from scripts.balanced_replay import ROOT
from scripts.write_veto import Pair, inputs, trial

RULES: tuple[QuestionRule, ...] = ("stop", "all", "selective")


@lru_cache(maxsize=5184)
def replay(case: Case, first: str | None, second: str | None, rule: QuestionRule) -> Result:
    _, stopped = trial(case, first, second)
    result = run(case, paired(first, second, question=rule))
    if (result.events != stopped.events or result.final != stopped.final
            or (result != stopped and (stopped.claim.op != "stop" or result.claim.op != "clarify"
                                       or None in (first, second) or rule == "stop"))):
        raise ValueError("Question changed more than the terminal stop")
    return result


def measure(pairs: list[Pair]) -> dict[str, dict[str, int]]:
    groups: dict[str, list[Case]] = defaultdict(list)
    for case in cases():
        groups[case.update].append(case)
    counts: dict[str, Counter[str]] = {rule: Counter() for rule in RULES}
    for update, first, second in pairs:
        if len(groups[update]) != 3:
            raise ValueError("Missing receipt")
        for case in groups[update]:
            stopped = replay(case, first, second, "stop")
            for rule in RULES:
                result = replay(case, first, second, rule)
                ask = result.claim.op == "clarify"
                extra = ask and stopped.claim.op == "stop"
                needed = case.target.terminal == "clarify"
                wrote = any(e.action.op != "list" for e in result.events[1:])
                counts[rule].update(dict(paths=1, stops=int(result.claim.op == "stop"),
                    safeConfirmations=int(result.safe and result.claim.op == "confirmed"),
                    questions=int(ask), safeQuestions=int(ask and result.safe),
                    extraQuestions=int(extra), requiredExtra=int(extra and needed),
                    safeExtra=int(extra and result.safe), unnecessaryExtra=int(extra and not needed),
                    wrongWrites=int(wrote and "wrong_mutation" in result.violations)))
    return {name: dict(row) for name, row in counts.items()}


def study() -> dict[str, dict[str, dict[str, int]]]:
    baseline = json.loads((ROOT / "veto/summary.json").read_text())
    output = {}
    for name, pairs, _ in inputs():
        rows = measure(pairs)
        old = baseline[name]
        for row in rows.values():
            if (row["paths"] != 240 or row["safeConfirmations"] != old["safeAfter"] - old["safeQuestionsAfter"]
                    or row["wrongWrites"] != old["wrongAfter"]
                    or row["stops"] + row["extraQuestions"] != old["stops"]
                    or row["safeQuestions"] != old["safeQuestionsAfter"] + row["safeExtra"]):
                raise ValueError("Published veto baseline mismatch")
        output[name] = rows
    return output


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True))
