"""Local publication hygiene checks. Only report categories and object IDs."""
import re
import subprocess
from collections import Counter
from pathlib import PurePosixPath

PATTERNS = {
    "key header": rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    "provider token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{40,}|(?:AKIA|ASIA)[A-Z0-9]{16}|sk-[\w-]{24,}|hf_\w{28,}|xox[baprs]-[\w-]{16,})",
    "literal credential": rb"""(?i)\b(?:password|secret|api[_-]?key|access[_-]?token|authorization)\b["']?\s*[:=]\s*["']?[^\s"']{8,}""",
    "URL credentials": rb"(?i)\b(?:https?|postgres(?:ql)?|mysql)://[^/\s:@]+:[^/\s@]+@",
    "local path": rb"(?i)(?:/(?:home|Users|workspace)/|[a-z]:\\Users\\)",
    "email": rb"(?i)[\w.+-]+@(?!users\.noreply\.github\.com\b)[a-z0-9.-]+\.[a-z]{2,}",
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])


def restricted(path: str) -> bool:
    name = PurePosixPath(path.lower())
    return (any(part.startswith(".env") or part in {"private", "held-out", "heldout", "held_out",
            "runs", ".venv", "credentials", ".ssh", ".aws"} for part in name.parts)
            or name.suffix in {".docx", ".gguf", ".sqlite", ".sqlite3", ".db", ".pem", ".key",
                               ".p12", ".zip", ".log", ".kdbx", ".safetensors"})


def scan(data: bytes) -> list[str]:
    if b"\x00" in data:
        return ["binary requires review"]
    return [name for name, pattern in PATTERNS.items() if re.search(pattern, data)]


def main() -> None:
    if git("rev-parse", "--is-shallow-repository").strip() != b"false":
        raise SystemExit("Full history required")
    objects = set(git("rev-list", "--objects", "--no-object-names", "--all").splitlines())
    objects.update(git("for-each-ref", "--format=%(objectname)", "refs/tags").splitlines())
    paths = set()
    for commit in git("rev-list", "--all").splitlines():
        paths.update(git("ls-tree", "-rz", "--name-only", commit.decode()).split(b"\0"))
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if entry:
            meta, path = entry.split(b"\t", 1)
            paths.add(path)
            objects.add(meta.split()[1])
    issues = 0
    for filename in sorted(paths):
        if filename and restricted(filename.decode(errors="replace")):
            issues += 1
            print("Restricted path found. Inspect historical and staged filenames locally.")
    counts: Counter[str] = Counter()
    for oid in sorted(objects):
        key = oid.decode()
        kind = git("cat-file", "-t", key).strip().decode()
        if kind == "tree":
            continue
        counts[kind] += 1
        for reason in scan(git("cat-file", kind, key)):
            print(key[:12], reason)
            issues += 1
    print(dict(counts), "review flags", issues)
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
