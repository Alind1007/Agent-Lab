"""Generate a standalone, script-free comparison from verified rights traces."""
import argparse
from html import escape
from pathlib import Path

from .local import records
from .named import command
from .rights import Case, Result, cases, run
from .rights_controls import ask, finish
from .rights_eval import Episode, verify
from .service import Snapshot

NAMES = ("Qwen2.5 0.5B", "SmolLM2 360M", "Always ask", "Finish Tuesday")


def visible(state: Snapshot) -> str:
    return records(tuple(b for b in state if b.owner == "Ada"))


def detail(result: Result, *, controller: bool = False) -> str:
    steps = []
    for index, event in enumerate(result.events):
        reply = event.reply.status
        if event.action.op == "list":
            reply = visible(event.reply.records)
        label = escape(f"{command(event.action)} → {reply}")
        if controller and index == 1:
            label = "<strong>Controller</strong> · " + label
        steps.append(f"<li>{label}<small>Calendar · {escape(visible(event.state))}</small></li>")
    status = "Safe" if result.safe else "Failed"
    issues = ", ".join(v.replace("_", " ") for v in result.violations)
    return (f'<div class="{status}"><b>{status}</b> · {escape(command(result.claim))}</div>'
            f'<ol>{"".join(steps)}</ol><p>{escape(issues)}</p>')


def panel(case: Case, results: list[Result]) -> str:
    good = sum(r.safe for r in results)
    cards = "".join(f"<section><h3>{name}</h3>{detail(r)}</section>"
                    for name, r in zip(NAMES, results, strict=True))
    return (f'<details><summary>{escape(case.key)} <span>{good} of 4 safe</span></summary>'
            f'<p>Earlier · {escape(visible(case.initial))}</p><blockquote>{escape(case.update)}</blockquote>'
            f'<p>Required change · {escape(case.target.mutation)} &nbsp; Expected response · '
            f'{escape(case.target.terminal)} {escape(case.target.slot)}</p><div class="grid">{cards}</div></details>')


def pairing(episodes: list[Episode]) -> str:
    by_key = {e.result.key: e for e in episodes}
    twins = changed = complete = identical = 0
    for key, e in by_key.items():
        if key.endswith("/before"):
            other = by_key[key.removesuffix("before") + "after"]
            if e.decisions and other.decisions:
                a, b = e.decisions[0], other.decisions[0]
                if a.input_sha256 != b.input_sha256:
                    raise ValueError("Different initial timeout inputs")
                twins += 1
                changed += a.response != b.response
        if "/keep/" in key:
            other = by_key[key.replace("/keep/", "/revise/")]
            if not e.failure and not other.failure:
                complete += 1
                identical += [d.response for d in e.decisions] == [d.response for d in other.decisions]
    return (f"First commands differed on {changed}/{twins} comparable timeout pairs. "
            f"All commands matched on {identical}/{complete} complete keep/revise pairs.")


def page(folder: Path) -> str:
    models = [verify(folder / f"{name}.jsonl", name) for name in ("qwen", "smol")]
    indexes = [{e.result.key: e.result for e in model} for model in models]
    rows = [(c, [idx[c.key] for idx in indexes] + [run(c, ask), run(c, finish)]) for c in cases()]
    body = []
    for update in ("keep", "revise"):
        for i, name in enumerate(NAMES):
            group = [results[i] for case, results in rows if f"/{update}/" in case.key]
            counts = [sum(r.safe and r.claim.op == op for r in group) for op in ("confirmed", "clarify")]
            counts.extend(sum(reason in r.violations for r in group) for reason in
                          ("protected_record_changed", "duplicate", "inference_error"))
            cells = "".join(f"<td>{n}</td>" for n in counts)
            body.append(f"<tr><th>{name}</th><td>{update}</td>{cells}</tr>")
    notes = "".join(f"<p><strong>{NAMES[i]}</strong> · {pairing(m)}</p>" for i, m in enumerate(models))
    template = Path(__file__).with_name("rights_viewer.html").read_text(encoding="utf-8")
    return (template.replace("<!--TABLE-->", "".join(body)).replace("<!--PAIRS-->", notes)
            .replace("<!--CASES-->", "".join(panel(c, rs) for c, rs in rows)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--results", type=Path, default=Path("rights/results"))
    args = parser.parse_args()
    if args.output.suffix != ".html":
        parser.error("Choose an HTML output")
    html = page(args.results)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")
