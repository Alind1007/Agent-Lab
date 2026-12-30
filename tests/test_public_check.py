from scripts.public_check import restricted, scan


def test_sensitive_fixtures() -> None:
    assert scan(b"gh" + b"p_" + b"x" * 36) == ["provider token"]
    assert scan(b"pass" + b"word=" + b"example-value") == ["literal credential"]
    assert scan(b"name" + b"@example.org") == ["email"]
    assert scan(b"owner@users.noreply.github.com") == []
    assert scan(b"binary\x00content") == ["binary requires review"]
    assert all(restricted(p) for p in ("data/held-out/a.json", ".env.local", "private/x", "m.GGUF"))
    assert not restricted("rights/results/smol.jsonl")
