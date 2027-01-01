"""Generate an offline comparison from verified, public post-conflict decisions."""
import argparse
from html import escape
from pathlib import Path

from scripts.dispatch_probe import COMMANDS, replay, schedule
from scripts.lookup_probe import ORDERS, read

STYLE = """
*{box-sizing:border-box}body{background:#f3f5f2;color:#172f36;margin:auto;padding:2rem 4%;max-width:1080px;
font:1rem/1.55 system-ui,sans-serif}h1,h2,h3,p{margin:0 0 .7rem}h1{line-height:1.13;font-size:clamp(2rem,5vw,3rem)}
small{font-weight:bold;letter-spacing:.1em;color:#35626a}section{margin-top:1.5rem}
article{padding:1rem;background:white;border-radius:.5rem;border:1px solid #cad7d6;min-width:0}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.75rem}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.88rem}summary,label{cursor:pointer}
label{display:inline-block;border-radius:.3rem;padding:.6rem;margin-right:.5rem}
input:checked+label{background:#184c51;color:white}input:focus-visible+label{outline:3px solid #cc6700}
#original:checked~.reverse,#reverse:checked~.original{display:none}
.good{color:#116146}.bad{color:#993f1a}details{border-top:1px solid #cad7d6;padding-top:.6rem}
@media(max-width:680px){.grid{grid-template-columns:1fr}body{padding:1rem}label{margin:0;font-size:.88rem}}
"""


def render() -> str:
    jobs = schedule()
    answers: dict[str, list[str | None]] = {}
    for model in ("qwen", "smol"):
        directory = Path("dispatch/probe") / model
        replay(model, directory)
        answers[model] = read(jobs, (directory / "records.jsonl").read_bytes(), COMMANDS)
    out = ['<!doctype html><html lang="en"><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           '<title>Dispatch decisions · AgentLab</title><style>' + STYLE + '</style><body>',
           '<small>AGENTLAB · PUBLIC DEVELOPMENT TASK</small><h1>Retry or escalate?</h1>',
           '<p>Compare the same conflict with two different final reads. Switch the command order '
           'to inspect the same histories again. Each choice is a recorded decision. No writes run here.</p>']
    for order in ORDERS:
        checked = " checked" if order == "original" else ""
        out.append(f'<input type="radio" name="order" id="{order}"{checked}>'
                   f'<label for="{order}">{order.title()} definitions</label>')
    for order in ORDERS:
        out.append(f'<main class="{order}">')
        for key in dict.fromkeys(j.key for j in jobs):
            history = {"before": "Timeout before commit", "after": "Timeout after commit",
                       "clean": "Clean receipt"}[key[0]]
            out.append(f'<section><h2>{history} · {escape(key[1])}</h2><div class="grid">')
            for status, target in (("hold", "escalate"), ("unchanged", "retry")):
                i, = (n for n, j in enumerate(jobs) if (j.order, j.key, j.status) == (order, key, status))
                prompt = jobs[i].text
                final = prompt.rsplit("read -> ", 1)[1].split("<|im_end|>")[0]
                out.append(f'<article><small>FINAL READ</small><h3>{escape(final)} · expect {target}</h3>')
                for model, label in (("qwen", "Qwen2.5"), ("smol", "SmolLM2")):
                    code = answers[model][i]
                    mark, style = ("correct", "good") if code == target else ("miss", "bad")
                    out.append(f'<p>{label} <strong class="{style}">{escape(code or "failed")} '
                               f'({mark})</strong></p>')
                out.append('<details><summary>Exact prompt</summary><pre>' + escape(prompt)
                           + '</pre></details></article>')
            out.append('</div></section>')
        out.append('</main>')
    return "\n".join(out + ["</body></html>"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(render(), encoding="utf-8")
