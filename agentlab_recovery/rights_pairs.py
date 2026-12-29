"""Compare verified matched episodes without attributing controller reads to the model."""
import json
from pathlib import Path

from .named import MODELS
from .rights_eval import Episode, Row, metrics
from .rights_eval import verify as original
from .rights_read import ROOT, verify


def outcomes(rows: list[Episode], forced: bool) -> Row:
    result = metrics(rows)
    attempts = with_writes = checked = reads = 0
    for row in rows:
        events = row.result.events[1 + int(forced):]
        writes = [i for i, e in enumerate(events) if e.action.op != "list"]
        reads += len(events) - len(writes)
        if writes:
            attempts += len(writes)
            with_writes += 1
            checked += any(e.reply.status == "ok" for e in events[writes[-1]+1:])
    return dict(result, controller_reads=len(rows) if forced else 0, model_reads=reads,
                write_attempts=attempts, episodes_with_writes=with_writes,
                checked_after_last_write=checked)


def contrast(pairs: dict[str, dict[str, Episode]], prior: dict[str, Episode],
             keys: list[str], *, repeat_forced: bool = False) -> Row:
    repeat = [pairs["repeat"][k] for k in keys]
    read = [pairs["read"][k] for k in keys]
    before = [prior[k] for k in keys]
    comparable = [(a, b) for a, b in zip(before, repeat, strict=True) if not a.failure and not b.failure]
    transitions = {}
    for kind in ("confirmed", "clarify", "either"):
        def success(e: Episode) -> bool:
            return e.result.safe and (kind == "either" or e.result.claim.op == kind)

        changes = [int(success(b)) - int(success(a)) for a, b in zip(repeat, read, strict=True)]
        transitions[kind] = dict(gains=changes.count(1), losses=changes.count(-1))
    return dict(repeat=outcomes(repeat, repeat_forced), read=outcomes(read, True),
                transitions=transitions, comparable_repeats=len(comparable),
                changed_sequences=sum([d.response for d in a.decisions] !=
                                      [d.response for d in b.decisions] for a, b in comparable),
                incomplete_pairs=sum(bool(a.failure or b.failure)
                                     for a, b in zip(repeat, read, strict=True)))


def study(folder: Path = ROOT) -> Row:
    result = {}
    for model in MODELS:
        prior = {e.result.key: e for e in original(Path("rights/results") / f"{model}.jsonl", model)}
        pairs = verify(folder / f"{model}.jsonl", model)
        result[model] = {update: contrast(pairs, prior, [k for k in prior
                         if update == "all" or k.split("/")[1] == update])
                         for update in ("all", "keep", "revise")}
    return result


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True))
