import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

from agentlab_recovery.rights_bundle import FILES, build


def test_replay_clean_extraction(tmp_path: Path) -> None:
    target = tmp_path / "kit.zip"
    build(target)
    with pytest.raises(FileExistsError):
        build(target)
    with ZipFile(target) as archive:
        assert set(archive.namelist()) == set(FILES) | {
            "guard.html", "paired.html", "original.html", "START.txt", "SHA256SUMS"}
        assert not any(name.endswith((".gguf", ".env", ".log")) for name in archive.namelist())
        archive.extractall(tmp_path)
    html = (tmp_path / "paired.html").read_text(encoding="utf-8")
    assert html.count("<details ") == html.count("<strong>Controller</strong>") == 96
    assert html.count("<section>") == 192
    for model in ("qwen", "smol"):
        for change in ("keep", "revise"):
            for fault in ("clean", "before", "after"):
                assert html.count(f'class="{model} {change} {fault}"') == 8
    guarded = (tmp_path / "guard.html").read_text(encoding="utf-8")
    assert guarded.count("<details ") == 96
    assert guarded.count("<strong>Controller</strong>") == 192
    assert guarded.count("Read + write guard") == 98
    assert "Unassisted repeat" not in guarded and "<!--" not in guarded
    command = [sys.executable, "-E", "-S", "-m", "agentlab_recovery.rights_bundle", "--check"]
    subprocess.run(command, cwd=tmp_path, check=True)
    (tmp_path / "START.txt").write_text("altered")
    bad = subprocess.run(command, cwd=tmp_path, capture_output=True)
    assert bad.returncode and b"checksum mismatch" in bad.stderr
