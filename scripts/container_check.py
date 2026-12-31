"""Run the local explorer image without external networking and verify its HTTP data."""
import argparse
import json
import subprocess
import time

from pathlib import Path

from agentlab_recovery.explorer import comparison, page


def docker(*args: str) -> str:
    return subprocess.check_output(["docker", *args], encoding="utf-8").strip()


# Run inside the container, on loopback. Return only digests and status codes.
PROBE = """
from hashlib import sha256
from http.client import HTTPConnection
import json, os, sys
from pathlib import Path
if os.getuid() == 0 or Path('/run/secrets/ca_bundle').exists():
    raise SystemExit('Unexpected runtime identity or build mount')
def request(method, route):
    conn = HTTPConnection('127.0.0.1', 8000, timeout=10)
    conn.request(method, route)
    response = conn.getresponse()
    data = response.read()
    conn.close()
    return response.status, data

out = {}
for route in sys.argv[1:]:
    status, data = request('GET', route)
    if status != 200:
        raise SystemExit(f'{route} returned {status}')
    if route != '/':
        data = json.dumps(json.loads(data), sort_keys=True).encode()
    out[route] = sha256(data).hexdigest()
if request('GET','/api/cases/unknown')[0] != 404 or request('POST','/api/summary')[0] != 405:
    raise SystemExit('Unexpected route handling')
print(json.dumps(out))
"""


def expected() -> dict[str, str]:
    from hashlib import sha256

    data = comparison(Path("named/results"))
    routes = {"/api/summary": data["summary"]}
    for model, feedback in data["feedback"].items():
        routes[f"/api/feedback/{model}"] = feedback
    for key in data["groups"]["menu"]:
        routes[f"/api/cases/{key}"] = {name: group[key] for name, group in data["groups"].items()}
    result = {route: sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()
              for route, value in routes.items()}
    result["/"] = sha256(page(data).encode()).hexdigest()
    return result


def check(image: str) -> None:
    routes = expected()
    container = docker("run", "--pull=never", "--rm", "--detach", "--read-only", "--network=none",
                       "--cap-drop=ALL", "--security-opt=no-new-privileges", "--", image)
    try:
        for _ in range(60):
            state = json.loads(docker("inspect", "--format", "{{json .State}}", container))
            if not state["Running"]:
                raise RuntimeError("Explorer exited before readiness")
            if state["Health"]["Status"] == "healthy":
                break
            time.sleep(1)
        else:
            raise TimeoutError("Explorer did not become healthy")
        observed = json.loads(docker("exec", container, "/app/.venv/bin/python", "-c", PROBE, *routes))
        if routes != observed:
            raise ValueError("Container differs from host replay")
        print(f"Verified {len(routes)} responses, HTTP 404 and HTTP 405.")
    finally:
        subprocess.run(["docker", "stop", "--time", "5", container], stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", nargs="?", default="agentlab-explorer:local")
    check(parser.parse_args().image)
