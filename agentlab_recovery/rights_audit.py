"""Offline protocol fingerprint and paired input checks, without inference."""
import hashlib
import json

from .named import command
from .rights import View, cases, reference, run
from .rights_prompt import VERSION, Turn, render
from .service import Action


def audit() -> dict[str, int | str]:
    paths: dict[str, list[Turn]] = {}

    def round_trip(view: View) -> Action:
        turn = render(view)
        turns.append(turn)
        return turn.parse(command(decide(view)))

    for case in cases():
        decide = reference(case.intent)
        turns: list[Turn] = []
        result = run(case, round_trip)
        if not result.safe:
            raise ValueError(f"Reference failed for {case.key}")
        paths[case.key] = turns

    pairs = 0
    for key, path in paths.items():
        if key.endswith("/before"):
            twin = paths[key.removesuffix("before") + "after"]
            if path[0] != twin[0] or path[1] == twin[1]:
                raise ValueError(f"Unexpected information boundary for {key}")
            pairs += 1
    digests = [t.digest for key in sorted(paths) for t in paths[key]]
    return dict(version=VERSION, assignments=len(paths), timeout_pairs=pairs,
                reference_turns=len(digests), unique_inputs=len(set(digests)),
                inputs_sha256=hashlib.sha256("".join(digests).encode()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
