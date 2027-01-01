import json
from html import escape
from pathlib import Path

from scripts.balanced import digest
from scripts.dispatch_probe import schedule
from scripts.dispatch_view import render


def test_view_matches_every_command_and_prompt() -> None:
    html = render()
    assert html.count("<article>") == html.count("<details>") == 16
    assert "<script" not in html and "https:" not in html and "http:" not in html
    for name, label in (("qwen", "Qwen2.5"), ("smol", "SmolLM2")):
        records = Path("dispatch/probe", name, "records.jsonl").read_bytes()
        commands = {r["prompt"]: r["command"] for r in map(json.loads, records.splitlines())}
        for job in schedule():
            prompt = escape(job.text)
            assert html.count(prompt) == 1
            article = html.split(prompt)[0].rsplit("<article>", 1)[-1]
            code = commands[digest(job.text.encode())]
            target = "escalate" if job.status == "hold" else "retry"
            mark, style = ("correct", "good") if code == target else ("miss", "bad")
            assert f'{label} <strong class="{style}">{code} ({mark})</strong>' in article
