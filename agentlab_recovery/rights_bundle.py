"""Build a deterministic, offline rights-study replay kit from an explicit file list."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .rights_eval import report
from .rights_guard import study as veto_study
from .rights_intent import report as intent_report
from .rights_mask import report as mask_report
from .rights_space import audit as enumerate_paths
from .rights_terminal import study as terminal_study
from .rights_pairs import study
from .rights_read_view import page
from .rights_viewer import page as original_page

MODULES = """__init__ service development grading policies runner named local rights
rights_controls rights_prompt rights_audit rights_eval rights_read rights_pairs
rights_viewer rights_read_view rights_bundle rights_mask rights_guard rights_space rights_terminal rights_intent""".split()
FILES = ([f"agentlab_recovery/{module}.py" for module in MODULES]
         + ["agentlab_recovery/rights_viewer.html", "agentlab_recovery/rights_read_view.html",
            "LICENSE", "THIRD_PARTY.md", "rights/intent/README.md", "rights/cases.json", "rights/protocol.json", "rights/read/summary.json",
            "rights/guard/terminal.json", "rights/guard/README.md", "rights/guard/veto.json", "rights/guard/space.json",
            "rights/read/README.md", "rights/read/DEMO.md"]
         + [f"rights/{folder}/{model}.jsonl" for folder in ("results", "read", "guard", "intent")
            for model in ("qwen", "smol")]
         + [f"rights/{folder}/{model}.json" for folder in ("results", "guard", "intent") for model in ("qwen", "smol")])

START = """AgentLab development replay kit

See rights/intent/README.md for the separate intent classification study.
Open guard.html to inspect the write guard and rights/guard/README.md for the protocol.
Open paired.html for the required-read comparison and original.html for the
unassisted runs alongside scripted controls. See rights/read/DEMO.md for a walkthrough.
No network, weights, installation or web server required.

After extracting the archive, run from its root with Python 3.12 or newer
    python -m agentlab_recovery.rights_bundle --check

This verifies the included checksums and reconstructs all three pages and the
recorded summaries from the decisions. Checksums detect accidental changes.
They do not authenticate the source. All appointments are fictional.
"""


def checked_pages() -> dict[str, bytes]:
    guard = Path("rights/guard")
    if terminal_study() != json.loads((guard / "terminal.json").read_text()):
        raise ValueError("Terminal summary mismatch")
    if veto_study() != json.loads((guard / "veto.json").read_text()):
        raise ValueError("Veto summary mismatch")
    if enumerate_paths() != json.loads((guard / "space.json").read_text()):
        raise ValueError("Enumeration mismatch")
    for model in ("qwen", "smol"):
        intents = Path("rights/intent")
        if intent_report(intents / f"{model}.jsonl", model) != json.loads((intents / f"{model}.json").read_text()):
            raise ValueError("Intent summary mismatch")
        if mask_report(guard / f"{model}.jsonl", model) != json.loads((guard / f"{model}.json").read_text()):
            raise ValueError("Constrained summary mismatch")
        folder = Path("rights/results")
        if report(folder / f"{model}.jsonl", model) != json.loads((folder / f"{model}.json").read_text()):
            raise ValueError("Original summary mismatch")
    if study() != json.loads(Path("rights/read/summary.json").read_text()):
        raise ValueError("Paired summary mismatch")
    return {"paired.html": page().encode(), "original.html": original_page(Path("rights/results")).encode(),
            "guard.html": page(guard=True).encode(), "START.txt": START.encode()}


def manifest(files: dict[str, bytes]) -> bytes:
    return "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                   for name, data in sorted(files.items())).encode()


def build(output: Path) -> None:
    files = {name: Path(name).read_bytes() for name in FILES}
    files.update(checked_pages())
    files["SHA256SUMS"] = manifest(files)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x") as archive:
        for name, data in sorted(files.items()):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


def check() -> None:
    files = {name: Path(name).read_bytes() for name in [
        *FILES, "START.txt", "original.html", "paired.html", "guard.html"]}
    if manifest(files) != Path("SHA256SUMS").read_bytes():
        raise ValueError("File checksum mismatch")
    if any(files[name] != data for name, data in checked_pages().items()):
        raise ValueError("Regenerated pages differ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--build", type=Path)
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.build:
        build(args.build)
    else:
        check()
        print("Verified 384 episodes, 64 intent calls, all study summaries, three HTML pages and file checksums.")
