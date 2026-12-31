"""Collect balanced development predictions with the pinned local CPU runtime."""
import argparse
import hashlib
import json
import subprocess
from http.client import HTTPException
from pathlib import Path

from agentlab_recovery.local import server
from agentlab_recovery.named import MODELS, decode

BUILD = "version: 1.2.0-dev (build 13735, commit fd36a77cf)"
CODES = tuple("ABCDE")


def prompts() -> list[str]:
    lines = subprocess.check_output(["node", "rights/intent/balanced.cjs", "prompts"])
    texts: list[str] = []
    for line in lines.splitlines():
        row = json.loads(line)
        if (set(row) != {"text", "commands"} or row["commands"] != list(CODES)
                or not isinstance(row["text"], str)):
            raise ValueError("Unexpected inference request")
        texts.append(row["text"])
    if len(texts) != 400 or len(set(texts)) != 400:
        raise ValueError("Expected 400 unique requests")
    return texts


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def manifest(model: str, texts: list[str], answers: bytes) -> dict[str, object]:
    name, revision, sha = MODELS[model]
    return dict(model=name, revision=revision, weights_sha256=sha, runtime=BUILD,
                protocol="balanced-v1", calls=len(texts), seed=42, temperature=0,
                max_tokens=16, threads=2, context=2048, cache_prompt=True,
                prompts_sha256=digest(json.dumps(texts).encode()), answers_sha256=digest(answers))


def predict(text: str) -> str | None:
    try:
        out = decode(text, CODES)
    except (OSError, HTTPException, RuntimeError, ValueError, KeyError, TypeError):
        return None
    if (out.command in CODES and type(out.input_tokens) is int and type(out.output_tokens) is int
            and 0 < out.input_tokens <= 2048
            and 0 < out.output_tokens <= 16):
        return out.command
    return None


def collect(model: str, executable: Path, weights: Path, directory: Path) -> None:
    texts = prompts()
    directory.mkdir(parents=True, exist_ok=False)
    path = directory / "answers.jsonl"
    with server(executable.resolve(), weights.resolve(), MODELS[model][2]) as version:
        if version.splitlines()[0] != BUILD:
            raise ValueError("Expected llama.cpp build 13735")
        with path.open("xb") as stream:
            for index, text in enumerate(texts, 1):
                stream.write((json.dumps(dict(prompt=text, code=predict(text))) + "\n").encode())
                if index % 25 == 0:
                    stream.flush()
                    print(model, index, flush=True)
    metadata = manifest(model, texts, path.read_bytes())
    (directory / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("executable", type=Path)
    parser.add_argument("weights", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    collect(args.model, args.executable, args.weights, args.directory)
