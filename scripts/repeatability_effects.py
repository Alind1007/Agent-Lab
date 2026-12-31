"""Post hoc SQLite outcomes for unique repeatability target decisions."""
import argparse
import json
from pathlib import Path

from agentlab_recovery.named import MODELS, command
from agentlab_recovery.rights import cases
from agentlab_recovery.rights_intent import execute
from scripts.balanced_replay import ROOT, schedule
from scripts.repeatability import Row, TARGETS, replay


def study(model: str, directory: Path) -> Row:
    summary = replay(model, directory)
    jobs = schedule()
    output: Row = {}
    for i in TARGETS:
        job = jobs[i]
        outcomes: Row = {}
        for code in sorted(set(str(summary["codes"][str(i)]))):
            label = job.meaning(None if code == "-" else code)
            paths = []
            for case in cases():
                if case.update != job.update:
                    continue
                result = execute(case, label)
                paths.append(dict(case=case.key, actions=[command(e.action) for e in result.events[1:]],
                                  claim=command(result.claim), safe=result.safe,
                                  violations=list(result.violations)))
            if len(paths) != 3:
                raise ValueError("Expected three receipts")
            outcomes[code] = dict(meaning=label, paths=paths)
        output[str(i)] = dict(update=job.update, decisions=outcomes)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    args = parser.parse_args()
    print(json.dumps(study(args.model, ROOT / "repeatability" / args.model), indent=2, sort_keys=True))
