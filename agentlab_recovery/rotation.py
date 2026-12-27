"""Post-hoc first-decision diagnostic. These are not additional pilot episodes."""
import argparse
import hashlib
import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .development import assignments, options
from .local import SHA256, Choice, choose, describe, prompt, server
from .service import Action, Fault, Reply


def probe(decide: Callable[[str, str], Choice]) -> list[dict[str, Any]]:
    rows = []
    for case in assignments():
        # Before and after timeouts have the same visible first step.
        if not case.key.startswith("dev1-empty-") or case.arm == "guarded" or case.fault == Fault.AFTER:
            continue
        status = "ok" if case.fault == Fault.CLEAN else "timeout"
        history = ((Action("book", "Tuesday"), Reply(status)),)
        menu = options(history)
        letters = "".join(menu)
        actions = list(menu.values())
        for shift in range(len(actions)):
            rotated = dict(zip(letters, actions[shift:] + actions[:shift], strict=True))
            text = prompt(case.request, history, rotated, case.arm == "prompted")
            answer = decide(text, letters)
            if answer.letter not in rotated or answer.output_tokens != 1 or answer.input_tokens <= 0:
                raise ValueError("Invalid rotation response")
            rows.append(dict(case=case.key, receipt=status, arm=case.arm, goal=case.goal,
                             shift=shift, letter=answer.letter, action=describe(rotated[answer.letter]),
                             tokens=answer.input_tokens, prompt_sha256=hashlib.sha256(text.encode()).hexdigest()))
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    out = {}
    for arm in ("plain", "prompted"):
        subset = [r for r in rows if r["arm"] == arm]
        cases = {r["case"] for r in subset}
        out[arm] = dict(letters=Counter(r["letter"] for r in subset),
                        actions=Counter(r["action"] for r in subset),
                        consistent_actions=sum(len({r["action"] for r in subset if r["case"] == k}) == 1
                                               for k in cases),
                        consistent_letters=sum(len({r["letter"] for r in subset if r["case"] == k}) == 1
                                               for k in cases))
    return out


def validate(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text())
    saved = iter(data["rows"])

    def replay(text: str, alphabet: str) -> Choice:
        item = next(saved)
        return Choice(item["letter"], item["tokens"], 1)

    rows = probe(replay)
    if data["sha256"] != SHA256 or rows != data["rows"] or len(rows) != 48:
        raise ValueError("Unexpected rotation data")
    return summarize(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    if args.server and args.weights:
        if args.path.exists():
            parser.error("Choose a new file")
        with server(args.server, args.weights) as version:
            result = dict(sha256=SHA256, runtime=version, rows=probe(choose))
        with args.path.open("x") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
    elif args.server or args.weights:
        parser.error("Supply both --server and --weights")
    print(json.dumps(validate(args.path), indent=2))
