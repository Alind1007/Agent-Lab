import json
from pathlib import Path

from agentlab_recovery.rights_space import audit


def test_exhaustive_counts() -> None:
    counts = audit()
    assert counts == json.loads(Path("rights/guard/space.json").read_text())
    # Seven read-only lengths. A single write can occupy any of the first
    # five free slots, followed by zero through the remaining number of reads.
    choices = 16 * 2 + 32 * 3
    assert counts["prefixes"] == 48 * 7 + choices * sum(range(2, 7))
    assert counts["terminal_paths"] == 7 * counts["prefixes"]
    # Safe paths require at least one verification read following any write.
    assert counts["safe_paths_with_write"] == 16 * sum(range(1, 6))
    assert counts["safe_paths"] == 32 * 7 + counts["safe_paths_with_write"]
    assert counts["initial_write_options"] == choices
    assert counts["matching_write_options"] == 16
    assert counts["initial_noop_moves"] == 32
