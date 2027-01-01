"""Verify the locked development environment, benchmark and optional local inference."""
import argparse
import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PY = (sys.executable, "-m")
APP = "agentlab_recovery"


def run(*args: str, stdin: bytes | None = None, capture: bool = False) -> bytes:
    print("+", " ".join(args), flush=True)
    proc = subprocess.run(args, cwd=ROOT, input=stdin, stdout=subprocess.PIPE if capture else None,
                          check=True)
    return proc.stdout or b""


def compare(actual: bytes, expected: str) -> None:
    if actual.replace(b"\r\n", b"\n") != (ROOT / expected).read_bytes().replace(b"\r\n", b"\n"):
        raise SystemExit(f"Reproduction mismatch: {expected}")


def javascript() -> list[dict[str, object]]:
    if not shutil.which("node"):
        raise SystemExit("Install Node.js 18+ and ensure node is on PATH.")
    if int(run("node", "-p", "process.versions.node.split('.')[0]", capture=True)) < 18:
        raise SystemExit("Node.js 18+ required.")
    run("node", "rights/test.cjs")
    base = "rights/intent/"
    for name in ("controls", "exact"):
        run("node", base + f"test_{name}.cjs")
        compare(run("node", base + name + ".cjs", capture=True), base + name + ".json")
    scripted = run("node", base + "test_balanced.cjs", capture=True)
    compare(scripted, base + "scripted.json")
    tool = base + "balanced.cjs"
    prompts = [json.loads(line) for line in run("node", tool, "prompts", capture=True).splitlines()]
    if len(prompts) != 400 or any(p["commands"] != list("ABCDE") for p in prompts):
        raise SystemExit("Unexpected balanced prompt schedule")
    answers = b"".join((json.dumps(dict(prompt=p["text"], code="A")) + "\n").encode()
                       for p in prompts)
    scored = run("node", tool, "score", stdin=answers, capture=True)
    if json.loads(scored) != json.loads(scripted)["fixedCode"]:
        raise SystemExit("Fixed-code CLI round trip failed")
    return prompts


def reproduction(out: Path) -> None:
    run(*PY, APP, "run", str(out))
    for directory in (str(out), "evidence"):
        for op in ("replay", "chart"):
            run(*PY, APP, op, directory)
    for name in ("scores.json", "traces.jsonl"):
        compare((out / name).read_bytes(), "evidence/" + name)
    run(*PY, APP + ".pilot", "pilot/results")
    run(*PY, APP + ".report", "pilot/results", str(out / "dashboard"))
    compare((out / "dashboard/summary.json").read_bytes(), "pilot/results/summary.json")
    run(*PY, APP + ".rotation", "pilot/results/rotation.json", capture=True)
    checks = [
        ("matched", ["named/results"], "named/results/summary.json"),
        ("intervention", [], "named/gate/summary.json"),
        ("feedback_report", [], "feedback/results/summary.json"),
        ("rights", ["--traces", str(out / "rights.jsonl")], "rights/summary.json"),
        ("rights_controls", [], "rights/controls.json"),
        ("lookup", [], "rights/lookup/summary.json"),
        ("dispatch", ["--traces", str(out / "dispatch.jsonl")], "dispatch/summary.json"),
        ("rights_audit", [], "rights/protocol.json"),
        ("rights_pairs", [], "rights/read/summary.json"),
        ("rights_guard", [], "rights/guard/veto.json"),
        ("rights_space", [], "rights/guard/space.json"),
        ("rights_terminal", [], "rights/guard/terminal.json"),
    ]
    for module, folder in (("rights_eval", "results"), ("rights_mask", "guard"), ("rights_intent", "intent")):
        for model in ("qwen", "smol"):
            path = f"rights/{folder}/{model}.json"
            checks.append((module, [model, path + "l"], path))
    for module, args, file in checks:
        compare(run(*PY, APP + "." + module, *args, capture=True), file)
    compare((out / "dispatch.jsonl").read_bytes(), "dispatch/traces.jsonl")
    for model in ("qwen", "smol"):
        feedback = f"dispatch/feedback/{model}"
        compare(run(*PY, "scripts.dispatch_feedback", model, feedback, capture=True),
                feedback + "/summary.json")
        dispatch = f"dispatch/probe/{model}"
        compare(run(*PY, "scripts.dispatch_probe", model, dispatch, capture=True),
                dispatch + "/summary.json")
        probe = f"rights/lookup/probe/{model}"
        compare(run(*PY, "scripts.lookup_probe", model, probe, capture=True),
                probe + "/summary.json")
        directory = f"rights/intent/balanced/{model}"
        compare(run(*PY, "scripts.balanced_replay", model, directory, capture=True),
                directory + "/summary.json")
        compare(run(*PY, "scripts.balanced_agreement", model, capture=True),
                directory + "/agreement.json")
        separator = f"rights/intent/separator/{model}"
        compare(run(*PY, "scripts.separator", model, separator, capture=True),
                separator + "/summary.json")
        repeat = f"rights/intent/repeatability/{model}"
        compare(run(*PY, "scripts.repeatability", model, repeat, capture=True),
                repeat + "/summary.json")
        compare(run(*PY, "scripts.repeatability_effects", model, capture=True),
                repeat + "/effects.json")
        uncached = f"rights/intent/uncached/{model}"
        compare(run(*PY, "scripts.uncached", model, uncached, capture=True),
                uncached + "/summary.json")
    compare(run(*PY, "scripts.write_veto", capture=True), "rights/intent/veto/summary.json")
    compare(run(*PY, "scripts.cancellation", capture=True), "rights/intent/cancellation/summary.json")
    compare(run(*PY, "scripts.clarification", capture=True), "rights/intent/clarification/summary.json")
    compare(run(*PY, "scripts.response", capture=True), "rights/intent/response/summary.json")
    compare(run(*PY, "scripts.response_stress", capture=True), "rights/intent/response/stress/summary.json")
    compare(run(*PY, "scripts.response_scope", capture=True), "rights/intent/response/scope/summary.json")
    compare(run(*PY, "scripts.response_coverage", capture=True), "rights/intent/response/coverage.json")
    compare(run(*PY, "scripts.family_design", capture=True), "research/family_design.json")
    compare(run(*PY, "scripts.bootstrap_check", capture=True), "research/bootstrap_check.json")
    compare(run(*PY, "scripts.dispatch_effects", capture=True), "dispatch/effects/summary.json")
    run(*PY, "scripts.dispatch_view", str(out / "dispatch.html"))
    run(*PY, "scripts.balanced_view", str(out / "layouts.html"))
    run(*PY, "scripts.response_view", str(out / "response.html"))
    run(*PY, "scripts.blind_review", "--export", str(out / "review"))
    run(*PY, APP + ".explorer", str(out / "matched.html"))
    run(*PY, APP + ".rights_viewer", str(out / "original.html"))
    run(*PY, APP + ".rights_read_view", str(out / "paired.html"))
    run(*PY, APP + ".rights_read_view", str(out / "guard.html"), "--guard")


def smoke(executable: Path, model: str, weights: Path, prompt: dict[str, object]) -> None:
    from agentlab_recovery.local import server
    from agentlab_recovery.named import MODELS, decode

    with server(executable.resolve(), weights.resolve(), MODELS[model][2]) as version:
        result = decode(str(prompt["text"]), tuple("ABCDE"))
        if (result.command not in tuple("ABCDE") or not 0 < result.input_tokens <= 2048
                or not 0 < result.output_tokens <= 16):
            raise SystemExit(f"Invalid {model} decoder output")
        print(f"{model} constrained decode passed on {version.splitlines()[0]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--qwen", type=Path)
    parser.add_argument("--smol", type=Path)
    args = parser.parse_args()
    if bool(args.server) != bool(args.qwen or args.smol):
        parser.error("Supply --server with --qwen and/or --smol, or omit all model options")
    print(f"Python {sys.version.split()[0]}, SQLite {sqlite3.sqlite_version}")
    prompts = javascript()
    run(*PY, "pytest", "-q")
    run(*PY, "mypy", "agentlab_recovery", "tests", "scripts")
    with TemporaryDirectory(prefix="agentlab-") as tmp:
        reproduction(Path(tmp))
    for model, weights in (("qwen", args.qwen), ("smol", args.smol)):
        if weights:
            smoke(args.server, model, weights, prompts[0])
    print("Verification passed." if args.server else "Verification passed. Local inference not requested.")


if __name__ == "__main__":
    main()
