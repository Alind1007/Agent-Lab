import asyncio
import json
from pathlib import Path

import httpx
import pytest

from agentlab_recovery.explorer import create_app, page
from agentlab_recovery.named import Output, run_case, schedule, settings


def test_offline_snapshot_escapes_embedded_markup() -> None:
    assert page({"sample": "</script><script>"}).count("</script>") == 1


def test_api_uses_read_only_replayed_data(tmp_path: Path) -> None:
    for model in ("qwen", "smol"):
        with (tmp_path / f"{model}.jsonl").open("w") as stream:
            print(json.dumps(dict(settings=settings(model))), file=stream)
            for case in schedule():
                row = run_case(case, lambda t, a: Output("stop", 100, 2))
                print(json.dumps(row), file=stream)

    async def exercise() -> None:
        transport = httpx.ASGITransport(app=create_app(tmp_path))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/")
            assert "/*DATA*/" not in response.text and "Matched booking" in response.text
            summary = (await client.get("/api/summary")).json()
            assert summary["systems"]["smol"]["total"]["stopped"] == 24
            case = (await client.get("/api/cases/empty-after-Wednesday")).json()
            assert set(case) == {"menu", "qwen", "smol"}
            assert (await client.get("/api/cases/unknown")).status_code == 404
            assert (await client.post("/api/summary")).status_code == 405

    asyncio.run(exercise())
    (tmp_path / "smol.jsonl").write_text("{}\n")
    with pytest.raises((ValueError, KeyError)):
        create_app(tmp_path)
