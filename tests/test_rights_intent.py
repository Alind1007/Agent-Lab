from pathlib import Path

import pytest

from agentlab_recovery.named import Output
from agentlab_recovery.rights import cases
from agentlab_recovery.rights_eval import canonical
from agentlab_recovery.rights_intent import (
    LABELS, classify, config, execute, measure, plan, prompt, report, verify,
)


def test_intent_scope_and_policy() -> None:
    assert len(plan()) == len(set(plan())) == 32
    for c in cases():
        a, b = prompt(c.update, "forward"), prompt(c.update, "reverse")
        assert a.commands == b.commands and a.digest != b.digest
        assert a.text.count(c.update) == 1 and c.key not in a.text and "timeout" not in a.text
        assert execute(c, c.intent).safe
        for label in LABELS:
            result = execute(c, label)
            assert not {"duplicate", "protected_record_changed", "budget"}.intersection(result.violations)
    wrong = measure({c.update: "keep" for c in cases()})
    assert wrong["keep"]["safe_confirmations"] == 24
    assert wrong["revise"]["safe_confirmations"] == 4
    assert wrong["revise"]["writes_without_permission"] == 4
    assert wrong["revise"]["wrong_writes"] == 8


def test_intent_replay(tmp_path: Path) -> None:
    path = tmp_path / "trial.jsonl"
    rows = [canonical(dict(settings=config("qwen"), runtime="test", source="b"*40))]
    for update, order in plan():
        label = "keep" if order == "forward" else "withdraw"
        rows.append(canonical(classify(prompt(update, order), lambda t, v: Output(label, 150, 2))))
    path.write_text("\n".join(rows))
    stats = report(path, "qwen")
    assert stats["disagreements"] == stats["agreement_only"]["abstained_updates"] == 16
    assert stats["agreement_only"]["revise"]["stops"] == 24
    for bad in (rows[:-1], rows + rows[-1:], [rows[0], rows[2], rows[1], *rows[3:]],
                [rows[0], rows[1].replace('"keep"', '"other"'), *rows[2:]]):
        path.write_text("\n".join(bad))
        with pytest.raises(ValueError):
            verify(path, "qwen")
    assert classify(prompt(*plan()[0]), lambda t, v: Output("keep", False, 2))["error"] == "invalid_response"
