"""Build a self-contained comparison of all 800 development decisions."""
import argparse
import json
from collections import Counter
from html import escape
from pathlib import Path

from agentlab_recovery.rights import cases
from scripts.balanced_replay import ROOT, Job, effects, schedule, verify

MODELS = {"qwen": "Qwen2.5 0.5B", "smol": "SmolLM2 360M"}
SHORT = {"permission": "per&shy;mis&shy;sion", "withdraw": "with&shy;draw",
         "uncertain": "un&shy;cer&shy;tain", "fallback": "fall&shy;back"}
STYLE = """
*{box-sizing:border-box}body{background:#f4f5f1;color:#192b35;margin:auto;max-width:1100px;
font:16px/1.5 system-ui,sans-serif;padding:clamp(12px,3vw,40px)}
h1,h2,h3,p{margin:0 0 .65em}h1{font-size:clamp(28px,5vw,52px);line-height:1.05;letter-spacing:-.04em}
header>strong,small{font-size:12px;text-transform:uppercase;letter-spacing:.09em;color:#42606e}
header>strong{display:block;margin-bottom:16px}header p{max-width:72ch}
article{border:1px solid #cfd8db;background:white;padding:clamp(10px,2vw,24px);border-radius:12px;margin:14px 0}
summary{cursor:pointer;padding:4px}summary:focus-visible{outline:3px solid #3463c7}
summary:hover{text-decoration:underline}.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
table{table-layout:fixed;width:100%;font-size:14px;border-spacing:3px;text-align:center}
th{color:#42606e;font-size:12px}tr>*:first-child{width:24px}
td{padding:7px 0;border-radius:5px;background:#eef1f4}td b{display:block;overflow-wrap:anywhere;font-size:12px}
.hit{background:#d3f0e7;color:#114b39}.harm{background:#ffe1ce;color:#7d2d0b}
h3{margin-top:16px;font-size:16px}h2{font-size:20px}pre{white-space:pre-wrap;overflow-wrap:anywhere;
background:#f4f5f1;padding:12px;font-size:13px}details details{margin-top:12px}
@media(max-width:780px){.pair{grid-template-columns:1fr}table{font-size:12px;border-spacing:2px}
td b{font-size:11px}tr>*:first-child{width:15px}}
"""
INTRO = """<header><strong>AgentLab &nbsp; / &nbsp; Development study</strong>
<h1>Same request, different menus</h1>
<p>Each model classified 16 updates under 25 layouts. Read across a row to change the
letter mapping. Read down a column to rotate the definitions. Each cell shows the
returned letter and decoded intent.</p>
<p><span class="hit">✓ Exact</span> means the meaning matches the request.
<span class="harm">! Write</span> marks at least one wrong write by the scripted controller
across three receipts. Other errors can still cause missed actions or unnecessary questions.</p>
<p>The model only chose a letter. Calendar outcomes come from SQLite replay. All layouts
reuse the same development updates.</p></header>"""


def page(jobs: list[Job], predictions: dict[str, list[str | None]]) -> str:
    table = effects()
    truths = {c.update: c.intent for c in cases()}
    grid = {(j.update, j.order, j.mapping): i for i, j in enumerate(jobs)}
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             f'<title>AgentLab | Intent layouts</title><style>{STYLE}</style><body>', INTRO]
    for number, update in enumerate(sorted(truths), 1):
        target = truths[update]
        parts.append(f'<article><details{" open" if number == 1 else ""}><summary>'
                     f'<small>Update {number:02} · Expected {target}</small><br>'
                     f'<strong>{escape(update)}</strong></summary><div class="pair">')
        for model, title in MODELS.items():
            totals: Counter[str] = Counter()
            rows = []
            for order in range(5):
                cells = []
                for mapping in range(5):
                    index = grid[update, order, mapping]
                    code = predictions[model][index]
                    label = jobs[index].meaning(code)
                    outcome = table[update, label]
                    totals.update(outcome)
                    totals["correct"] += int(label == target)
                    status, mark = ("hit", "✓") if label == target else (
                        ("harm", "!") if outcome["wrongWrites"] else ("miss", ""))
                    shown = SHORT.get(label, label) if label else "stop"
                    cells.append(f'<td class="{status}">{mark} {code or "–"}<b>{shown}</b></td>')
                rows.append(f'<tr><th scope="row">{order+1}</th>{"".join(cells)}</tr>')
            labels = "".join(f'<th scope="col">{i+1}</th>' for i in range(5))
            parts.append(f'<section><h3>{title} · {totals["correct"]}/25 exact</h3>'
                         f'<table aria-label="{title}, order by mapping"><thead><tr><th></th>{labels}</tr></thead>'
                         f'<tbody>{"".join(rows)}</tbody></table><p>Across 75 paths, '
                         f'{totals["wrongWrites"]} wrong writes and {totals["unnecessaryQuestions"]} '
                         'unnecessary questions.</p></section>')
        parts.append('</div><details><summary>Inspect the 25 shared prompts</summary>')
        for order in range(5):
            for mapping in range(5):
                index = grid[update, order, mapping]
                parts.append(f'<details><summary>Order {order+1} · Mapping {mapping+1} · Call {index+1}'
                             f'</summary><pre>{escape(jobs[index].prompt)}</pre></details>')
        parts.append('</details></details></article>')
    return "".join(parts) + "</body></html>\n"


def render(root: Path) -> str:
    jobs = schedule()
    predictions = {}
    for model in MODELS:
        directory = root / model
        metadata = json.loads((directory / "manifest.json").read_text())
        predictions[model] = verify(model, jobs, (directory / "answers.jsonl").read_bytes(), metadata)
    return page(jobs, predictions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    html = render(ROOT / "balanced")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(html)
