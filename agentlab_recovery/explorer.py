"""Build a portable snapshot or expose the same replayed data via a read-only API."""
import argparse
import json
from pathlib import Path
from typing import TYPE_CHECKING

from .feedback_report import study as feedback_study
from .intervention import study
from .matched import compare
from .named import Row

if TYPE_CHECKING:
    from fastapi import FastAPI


def page(dataset: Row) -> str:
    template = Path(__file__).with_name("explorer.html").read_text(encoding="utf-8")
    payload = json.dumps(dataset, separators=(",", ":"), allow_nan=False)
    return template.replace("/*DATA*/", payload.replace("<", r"\u003c"))


def comparison(folder: Path) -> Row:
    data = compare(folder)
    if (folder.parent / "gate").is_dir():
        experiment = study(folder.parent)
        for model, group in experiment["groups"].items():
            name = model + "_gate"
            data["groups"][name] = group
            data["summary"]["systems"][name] = experiment["summary"][model]
    feedback = folder.parent.parent / "feedback" / "results"
    if feedback.is_dir():
        data["feedback"] = feedback_study(feedback)
    return data


def create_app(folder: Path = Path("named/results")) -> "FastAPI":
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import HTMLResponse

    dataset = comparison(folder)
    snapshot = page(dataset)
    app = FastAPI(title="AgentLab development comparisons", docs_url=None, redoc_url=None)

    @app.get("/", response_class=HTMLResponse)
    def dashboard() -> str:
        return snapshot

    @app.get("/api/summary")
    def summary() -> Row:
        return dict(dataset["summary"])

    @app.get("/api/feedback/{model}")
    def feedback(model: str) -> Row:
        results = dataset.get("feedback", {})
        if model not in results:
            raise HTTPException(404, "Unknown model")
        return dict(results[model])

    @app.get("/api/cases/{key}")
    def cases(key: str) -> Row:
        if key not in dataset["groups"]["menu"]:
            raise HTTPException(404, "Unknown case")
        return {name: group[key] for name, group in dataset["groups"].items()}

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(page(comparison(Path("named/results"))), encoding="utf-8")
