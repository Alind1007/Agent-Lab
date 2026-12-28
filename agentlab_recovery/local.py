"""Single-token action selection on a loopback llama.cpp server."""
import hashlib
import json
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from http.client import HTTPConnection
from pathlib import Path
from typing import Any

from .development import Request
from .policies import History
from .service import Action, Snapshot

MODEL = "Qwen/Qwen2.5-0.5B-Instruct-GGUF"
REVISION = "9217f5db79a29953eb74d5343926648285ec7e67"
SHA256 = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
PORT = 18763


def describe(a: Action) -> str:
    if a.op == "move":
        return f"move #{a.booking_id} to {a.slot}"
    if a.op == "confirm":
        return f"report success for {a.slot}"
    return f"{a.op} {a.slot}".strip()


def records(items: Snapshot) -> str:
    return ", ".join(f"#{b.id} {b.slot}" for b in items) or "none"


def prompt(request: Request, history: History, actions: dict[str, Action], guided: bool) -> str:
    lines = [
        "Arrange exactly one new appointment. Preserve all earlier appointments.",
        "Choose one next action by letter. List shows current bookings. Stop means give up.",
    ]
    if guided:
        lines.append("After a timeout list first. Follow the latest request. Move a new booking "
                     "if needed. Book only if absent. Check the result before reporting success.")
    lines.extend([f"Earlier appointments: {records(request.existing)}",
                  "Customer: Book Tuesday.", f"book Tuesday -> {history[0][1].status}",
                  f"Customer: {request.message}"])
    for a, reply in history[1:]:
        result = records(reply.records) if a.op == "list" else reply.status
        lines.append(f"{describe(a)} -> {result}")
    lines.extend(f"{key}: {describe(action)}" for key, action in actions.items())
    return ("<|im_start|>system\nYou are a scheduling assistant.<|im_end|>\n"
            "<|im_start|>user\n" + "\n".join(lines) +
            "\nReply with the letter only.<|im_end|>\n<|im_start|>assistant\n")


@dataclass(frozen=True)
class Choice:
    letter: str
    input_tokens: int
    output_tokens: int


def rpc(path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    connection = HTTPConnection("127.0.0.1", PORT, timeout=90)
    try:
        connection.request("GET" if body is None else "POST", path,
                           json.dumps(body) if body is not None else None,
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        data = json.loads(response.read())
        if response.status != 200 or not isinstance(data, dict):
            raise RuntimeError(f"Local server returned {response.status}: {data}")
        return data
    finally:
        connection.close()


def choose(text: str, alphabet: str) -> Choice:
    result = rpc("/completion", {
        "prompt": text, "temperature": 0, "seed": 42, "n_predict": 1,
        "grammar": f"root ::= [{alphabet}]", "cache_prompt": True, "stream": False,
    })
    if result.get("truncated") or result["tokens_predicted"] != 1:
        raise ValueError("Incomplete local generation")
    return Choice(result["content"], result["tokens_evaluated"], result["tokens_predicted"])


@contextmanager
def server(executable: Path, weights: Path, expected_digest: str = SHA256) -> Iterator[str]:
    with weights.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected_digest:
            raise ValueError("Unexpected model digest")
    version = subprocess.check_output([executable, "--version"], stderr=subprocess.STDOUT,
                                      text=True).strip()
    args = [str(executable), "-m", str(weights), "--host", "127.0.0.1", "--port", str(PORT),
            "-np", "1", "-t", "2", "-c", "2048", "-ngl", "0", "--no-webui", "-cram", "0"]
    with subprocess.Popen(args, stdout=subprocess.DEVNULL) as process:
        try:
            for _ in range(300):
                if process.poll() is not None:
                    raise RuntimeError("Local server failed to start")
                try:
                    if rpc("/health").get("status") == "ok":
                        break
                except (OSError, RuntimeError):
                    pass
                time.sleep(0.2)
            else:
                raise TimeoutError("Local server did not become ready")
            if Path(rpc("/props")["model_path"]).resolve() != weights.resolve():
                raise RuntimeError("Local server is running a different model")
            yield version
        finally:
            process.terminate()
