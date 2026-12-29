"""Static, filterable side-by-side traces of the controller-read experiment."""
import argparse
from html import escape
from pathlib import Path

from .rights import Case, cases
from .rights_eval import Episode
from .rights_mask import FOLDER, verify as masked_rows
from .rights_pairs import outcomes
from .rights_read import ROOT, verify
from .rights_viewer import detail, visible

MODELS = {"qwen": "Qwen2.5 0.5B", "smol": "SmolLM2 360M"}
ARMS = {"repeat": "Unassisted repeat", "read": "Controller read"}


MASK = {"read": "Controller read", "masked": "Read + write guard"}


def panel(case: Case, model: str, pair: dict[str, Episode]) -> str:
    task, update, fault = case.key.split("/")
    labels = MASK if "masked" in pair else ARMS
    first, second = labels
    delta = int(pair[second].result.safe) - int(pair[first].result.safe)
    change = {1: "Gain", -1: "Loss", 0: "Both safe" if pair["read"].result.safe else "Neither safe"}[delta]
    cards = []
    for arm, title in labels.items():
        row = pair[arm]
        if row.failure:
            change = "Inference failure"
        cards.append(f'<section><h3>{title}</h3>{detail(row.result, controller=arm != "repeat")}</section>')
    return (f'<details class="{model} {update} {fault}"><summary><b>{escape(task.title())}</b>'
            f' · {MODELS[model]} · {update} · {fault}<span>{change}</span></summary>'
            f'<blockquote>{escape(case.update)}</blockquote>'
            f'<p>Earlier appointments · {escape(visible(case.initial))}</p>'
            f'<p>Expected change · {escape(case.target.mutation)} &nbsp; Response · '
            f'{escape(case.target.terminal)} {escape(case.target.slot)}</p>'
            f'<div class="pair">{"".join(cards)}</div></details>')


def page(folder: Path = ROOT, *, guard: bool = False) -> str:
    table = []
    panels = []
    for model, title in MODELS.items():
        arms = verify(folder / f"{model}.jsonl", model)
        if guard:
            arms = dict(read=arms["read"], masked=masked_rows(FOLDER / f"{model}.jsonl", model))
        for arm, label in (MASK if guard else ARMS).items():
            stats = outcomes(list(arms[arm].values()), arm != "repeat")
            table.append(f'<tr><th>{title}</th><td>{label}</td>'
                         f'<td>{stats["safe_confirmations"]}</td><td>{stats["safe_clarifications"]}</td>'
                         f'<td>{stats["duplicate"]}</td><td>{stats["protected_record_changed"]}</td>'
                         f'<td>{stats["checked_after_last_write"]} / {stats["episodes_with_writes"]}</td>'
                         f'<td>{stats["inference_failures"]}</td></tr>')
        for case in cases():
            panels.append(panel(case, model, {arm: rows[case.key] for arm, rows in arms.items()}))
    template = Path(__file__).with_name("rights_read_view.html").read_text(encoding="utf-8")
    if guard:
        title = "Write guard"
        question = "What changes when unsafe writes disappear?"
        intro = ("Both runs start with a Tuesday booking attempt and a controller read. "
                 "The guard limits writes using visible records and history. It cannot tell "
                 "which change the customer wants. Gains and losses compare safe outcomes.")
    else:
        title = "Required calendar check"
        question = "Does a calendar check help?"
        intro = ("Both runs start with a Tuesday booking attempt. In one run, a controller checks "
                 "the calendar before the model acts. That leaves six recovery calls instead of seven.")
    template = (template.replace("<!--TITLE-->", title).replace("<!--QUESTION-->", question)
                .replace("<!--INTRO-->", intro))
    return template.replace("<!--ROWS-->", "".join(table)).replace("<!--TRACES-->", "".join(panels))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--guard", action="store_true")
    args = parser.parse_args()
    if args.output.suffix != ".html":
        parser.error("Choose an HTML output")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(page(guard=args.guard), encoding="utf-8")
