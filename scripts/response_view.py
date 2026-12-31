"""Export the assisted development paths as a self-contained offline comparison."""
import argparse
import json
from pathlib import Path

from agentlab_recovery.named import command
from agentlab_recovery.rights import Result
from agentlab_recovery.service import Event, Snapshot
from scripts.response_scope import filtered
from scripts.response_stress import Exposure, paths


def visible(records: Snapshot) -> str:
    return ", ".join(f"#{b.id} {b.slot}" for b in records if b.owner == "Ada") or "empty"


def line(event: Event) -> str:
    text = visible(event.reply.records) if event.action.op == "list" else event.reply.status
    return command(event.action) + " → " + text


def describe(item: Exposure, result: Result) -> dict[str, object]:
    extra = result.events[len(item.silent.events):]
    status = ("Completed" if result.safe else "Stopped" if result.claim.op == "stop"
              else "Open question" if result.claim.op == "clarify"
              else "Wrong write" if any(e.action.op != "list" for e in extra) else "Wrong outcome")
    return dict(status=status, claim=command(result.claim), records=visible(result.final),
                tools=[line(e) for e in extra], violations=list(result.violations))


def detail(item: Exposure) -> dict[str, object]:
    silent = describe(item, item.silent)
    replies = {"silence": [silent, silent]}
    for choice, result in (*item.mistakes, (item.case.target.slot, item.ideal)):
        checked, admitted = filtered(item, choice, result)
        replies[choice] = [describe(item, result), dict(describe(item, checked), admitted=admitted)]
    return dict(key=item.case.key, update=item.case.update, goal=item.case.target.slot,
                first=item.first, second=item.second, initial=visible(item.case.initial),
                history=[line(e) for e in item.silent.events], replies=replies)


def render() -> str:
    payload = {name: [detail(row) for row in rows] for name, rows in paths()}
    data = json.dumps(payload, separators=(",", ":")).replace("<", r"\u003c")
    return Path(__file__).with_suffix(".html").read_text(encoding="utf-8").replace("<!--DATA-->", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    page = render()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(page)
