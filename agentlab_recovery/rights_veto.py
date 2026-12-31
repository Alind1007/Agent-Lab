"""Require a second decoded plan to agree before a recovery write."""
from collections.abc import Callable

from .named import command
from .rights import View, reference
from .rights_guard import constrained
from .rights_intent import LABELS
from .service import Action


def paired(primary: str | None, second: str | None, *, cancellation_only: bool = False) -> Callable[[View], Action]:
    """Use only classifier predictions and the public view. Never substitute a write."""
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
            if check is None or check(view) != proposed:
                return Action("stop")
        return proposed

    return decide
