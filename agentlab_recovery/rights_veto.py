"""Require a second decoded plan to agree before a recovery write."""
from collections.abc import Callable
from typing import Literal

from .named import command
from .rights import View, reference
from .rights_guard import constrained
from .rights_intent import LABELS
from .service import Action


QuestionRule = Literal["stop", "all", "selective"]


def paired(primary: str | None, second: str | None, *, cancellation_only: bool = False,
           question: QuestionRule = "stop") -> Callable[[View], Action]:
    """Use only classifier predictions and the public view. Never substitute a write."""
    if question not in ("stop", "all", "selective"):
        raise ValueError("Unknown question rule")
    for prediction in (primary, second):
        if prediction is not None and prediction not in LABELS:
            raise ValueError("Unknown predicted intent")
    lead = reference(primary) if primary is not None else None
    check = reference(second) if second is not None else None

    def decide(view: View) -> Action:
        if lead is None:
            return Action("stop")
        proposed = constrained(view).parse(command(lead(view)))
        if proposed.op == "cancel" or (not cancellation_only and proposed.op in ("book", "move")):
            if check is None:
                return Action("stop")
            alternative = check(view)
            if alternative != proposed:
                if question == "all" or (question == "selective" and alternative.op == "clarify"):
                    # The uncertain plan reports the latest public slot before asking.
                    ask = reference("uncertain")(view)
                    return constrained(view).parse(command(ask))
                return Action("stop")
        return proposed

    return decide
