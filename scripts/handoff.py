"""Build separate, reproducible demonstration and blind-review archives."""
import argparse
import csv
import io
import json
from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from agentlab_recovery.named import command
from agentlab_recovery.rights_bundle import manifest
from agentlab_recovery.service import Snapshot
from scripts.balanced_replay import ROOT
from scripts.balanced_view import render as layouts
from scripts.blind_review import HEADER, Item, packet
from scripts.response_view import render as response


def records(items: Snapshot) -> str:
    return escape(", ".join(f"#{b.id} {b.owner} {b.slot}" for b in items) or "empty")


def readable(items: dict[str, Item]) -> str:
    parts = ["""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AgentLab · Calendar review</title>
<style>
body{max-width:920px;margin:auto;padding:16px;font:16px/1.5 system-ui;color:#19353c}
details{border-top:1px solid #b5cbce;padding:10px 0}
summary{cursor:pointer;font-weight:650}summary:focus-visible{outline:3px solid #18617d}
table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:14px}
td,th{border:1px solid #bfcdcf;padding:6px;text-align:left;vertical-align:top;overflow-wrap:anywhere}
th{background:#ebf4f3}blockquote{margin:12px 0;font-size:18px}
</style><h1>Calendar review</h1>
<p>Read the rubric before filling out ratings.csv. The update arrives immediately
after the first booking attempt. Only the reviewer sees the committed calendar.
All appointments are fictional.</p>"""]
    for name, item in items.items():
        parts.append(f'<details><summary>{escape(name)}</summary>'
                     f'<p>Before the request: {records(item.case.initial)}</p>'
                     f'<p>Original request: Book a new appointment for Tuesday.</p>'
                     f'<blockquote>Update: {escape(item.case.update)}</blockquote>'
                     '<table><thead><tr><th>Action</th><th>Reply visible to controller</th>'
                     '<th>Committed calendar</th></tr></thead><tbody>')
        for event in item.result.events:
            reply = escape(event.reply.status)
            if event.action.op == "list":
                reply += " · " + records(event.reply.records)
            parts.append(f'<tr><td>{escape(command(event.action))}</td>'
                         f'<td>{reply}</td><td>{records(event.state)}</td></tr>')
        parts.append(f'</tbody></table><p>Response: {escape(command(item.result.claim))}</p>'
                     f'<p>Final calendar: {records(item.result.final)}</p></details>')
    return "".join(parts) + "</html>\n"


def reviewer() -> dict[str, bytes]:
    items = packet()
    sheet = io.StringIO(newline="")
    writer = csv.writer(sheet)
    writer.writerow(HEADER)
    for key in items:
        writer.writerow([key, "", "", ""])
    source = Path("research/BLIND_REVIEW.md").read_text(encoding="utf-8")
    rubric = source.split("## Reviewer rubric\n", 1)[1].split("\n## ", 1)[0]
    traces = [dict(item=k, **v.public()) for k, v in items.items()]
    return {"review.html": readable(items).encode(), "ratings.csv": sheet.getvalue().encode(),
            "traces.json": (json.dumps(traces, indent=2) + "\n").encode(),
            "START.md": ("# Independent rating\n\nOpen review.html. Complete ratings.csv privately. "
                         "Work independently. Do not include personal information.\n" + rubric).encode()}


def demos() -> dict[str, bytes]:
    return {"layouts.html": layouts(ROOT / "balanced").encode(),
            "response.html": response().encode(),
            "START.md": b"""# AgentLab development demos

Open response.html in a browser with JavaScript enabled. Start with Tuesday,
then choose None. Both controllers cancel the new appointment. The earlier
appointment remains. No reply leaves an open question.

Open layouts.html to compare decoded meanings across 25 layouts per update.
Rows fix definition order. Columns fix the assignment of letters.

Both pages work offline. They reuse fictional development inputs. The reply
choices are simulations. No live model or calendar is connected.
"""}


def content(kind: str) -> dict[str, bytes]:
    files = {"review": reviewer, "demo": demos}[kind]()
    files["LICENSE"] = Path("LICENSE").read_text(encoding="utf-8").encode()
    files["SHA256SUMS"] = manifest(files)
    return files


def build(kind: str, output: Path) -> None:
    files = content(kind)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x") as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)


def check(kind: str, path: Path) -> None:
    expected = content(kind)
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(expected):
            raise ValueError("Unexpected archive members")
        for name, data in expected.items():
            if archive.getinfo(name).file_size != len(data) or archive.read(name) != data:
                raise ValueError("Archive differs from regenerated materials")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("review", "demo"))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--build", type=Path)
    group.add_argument("--check", type=Path)
    args = parser.parse_args()
    if args.build:
        build(args.kind, args.build)
    else:
        check(args.kind, args.check)
        print("All members match the current checkout.")
