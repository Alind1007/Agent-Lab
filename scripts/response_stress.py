"""Enumerate accidental selections on each question with a specified target."""
import json
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache

from agentlab_recovery.rights import Case, Result, cases, run
from agentlab_recovery.rights_response import Assisted
from scripts.balanced_replay import ROOT
from scripts.response import simulate
from scripts.write_veto import inputs

CHOICES = ("Tuesday", "Wednesday", "none")


@dataclass(frozen=True)
class Exposure:
    case: Case
    first: str | None
    second: str | None
    silent: Result
    ideal: Result
    mistakes: tuple[tuple[str, Result], ...]


@lru_cache(maxsize=2048)
def exposure(case: Case, first: str | None, second: str | None) -> Exposure | None:
    if case.target.terminal != "confirmed":
        return None
    ideal, asked, answer = simulate(case, first, second, "ideal")
    if not asked:
        return None
    silent, _, _ = simulate(case, first, second, "silence")
    if not ideal.safe or answer != case.target.slot or silent.claim.op != "clarify":
        raise ValueError("Unexpected eligibility")
    mistakes = []
    for choice in (*CHOICES, "defer", "invalid"):
        if choice == answer:
            continue
        policy = Assisted(first, second, lambda _: choice)
        result = run(case, policy)
        if (policy.question != silent.claim or result.events[:len(silent.events)] != silent.events
                or result.safe or len(result.events) - len(silent.events) > 3):
            raise ValueError("Stress intervention changed the question or met the original goal")
        if choice == "defer":
            if result != silent:
                raise ValueError("Deferral changed the result")
        elif choice == "invalid":
            if result.events != silent.events or result.claim.op != "stop":
                raise ValueError("Invalid selection did not stop")
        else:
            mistakes.append((choice, result))
    if len(mistakes) != 2:
        raise ValueError("Expected two alternative selections")
    return Exposure(case, first, second, silent, ideal, tuple(mistakes))


def paths() -> Iterator[tuple[str, list[Exposure]]]:
    groups: dict[str, list[Case]] = defaultdict(list)
    for case in cases():
        groups[case.update].append(case)
    prior = json.loads((ROOT / "response/summary.json").read_text())
    for name, pairs, _ in inputs():
        exposed = []
        for update, first, second in pairs:
            for case in groups[update]:
                item = exposure(case, first, second)
                if item is not None:
                    exposed.append(item)
        if len(exposed) != prior[name]["ideal"]["replies"]:
            raise ValueError("Eligible count does not match the assisted study")
        yield name, exposed


def measure(rows: list[Exposure]) -> dict[str, int]:
    counts: Counter[str] = Counter(eligible=len(rows), trials=0, exposedPaths=0,
                                   wrongWrites=0, mismatchedConfirmations=0, mismatchWithoutWrite=0,
                                   refusals=0, extraTools=0, wrongCancellations=0)
    for item in rows:
        exposed = False
        for _, result in item.mistakes:
            extra = result.events[len(item.silent.events):]
            writes = [e.action.op for e in extra if e.action.op != "list"]
            if (len(writes) > 1 or (writes and "wrong_mutation" not in result.violations)
                    or result.claim.op not in ("confirmed", "stop")):
                raise ValueError("Unexpected assisted outcome")
            exposed |= bool(writes)
            confirmed = result.claim.op == "confirmed"
            counts.update(dict(trials=1, wrongWrites=int(bool(writes)),
                               mismatchedConfirmations=int(confirmed), mismatchWithoutWrite=int(confirmed and not writes),
                               refusals=int(not confirmed), extraTools=len(extra),
                               wrongCancellations=int("cancel" in writes)))
        counts["exposedPaths"] += int(exposed)
    return dict(counts)


if __name__ == "__main__":
    print(json.dumps({name: measure(rows) for name, rows in paths()}, indent=2, sort_keys=True))
