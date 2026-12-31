import asyncio
import json
from hashlib import sha256
from pathlib import Path

import httpx

from agentlab_recovery.explorer import create_app
from scripts.container_check import expected
from scripts.public_check import restricted


def test_probe_matches_public_api() -> None:
    endpoints = expected()
    assert len([p for p in endpoints if p.startswith("/api/cases/")]) == 24
    assert {"/", "/api/summary", "/api/feedback/qwen", "/api/feedback/smol"} <= endpoints.keys()

    async def check() -> None:
        transport = httpx.ASGITransport(app=create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            for path, digest in endpoints.items():
                response = await client.get(path)
                assert response.status_code == 200
                body = response.content if path == "/" else json.dumps(response.json(), sort_keys=True).encode()
                assert sha256(body).hexdigest() == digest

    asyncio.run(check())


def test_docker_context_only_includes_named_files() -> None:
    rules = [s for s in Path(".dockerignore").read_text().splitlines() if s and not s.startswith("#")]
    assert rules[0] == "**"
    for rule in rules[1:]:
        name = rule.removeprefix("!")
        assert name != rule and not set("*?[]").intersection(name)
        assert not restricted(name) and Path(name).is_file() and not Path(name).is_symlink()
