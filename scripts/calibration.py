"""Local family variability report. Emit aggregate counts only after overlap checks."""
import json
import sys
from dataclasses import asdict

from agentlab_recovery.inference import Observation, calibration_profile
from agentlab_recovery.service import Fault
from scripts.split_check import normalize, partitions, unique


def report(raw: str) -> tuple[int, dict[str, object]]:
    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {"partitions", "contrast", "observations"}:
        raise ValueError
    checks, blocked = partitions(json.dumps(data["partitions"]))
    result: dict[str, object] = {"screen": checks}
    if blocked:
        return 1, result
    plan = data["contrast"]
    if not isinstance(plan, dict) or set(plan) != {"control", "candidate", "fault", "repeats"}:
        raise ValueError
    if not all(isinstance(plan[k], str) for k in ("control", "candidate", "fault")):
        raise ValueError
    mapping = {row["task"]: row["family"] for row in data["partitions"]["calibration"]}
    families = set(mapping.values())
    if len({normalize(f) for f in families}) != len(families):
        raise ValueError
    if not isinstance(data["observations"], list):
        raise ValueError
    rows = []
    for row in data["observations"]:
        if not isinstance(row, dict) or set(row) != set(Observation.__annotations__):
            raise ValueError
        rows.append(Observation(row["family"], row["task"], row["repeat"], row["system"],
                                Fault(row["fault"]), row["revised"], row["safe"], row["split"]))
    profile = calibration_profile(rows, plan["control"], plan["candidate"], Fault(plan["fault"]),
                                  task_families=mapping, repeats=plan["repeats"])
    result["calibration"] = asdict(profile)
    return 0, result


def main() -> int:
    try:
        status, result = report(sys.stdin.buffer.read().decode("utf-8"))
    except (ValueError, TypeError, KeyError, OSError, RecursionError, OverflowError):
        print("Invalid calibration design, observations or reference data.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
