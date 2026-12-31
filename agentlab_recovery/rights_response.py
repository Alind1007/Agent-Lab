"""One explicit customer decision after a veto. Use one instance per episode."""
from collections.abc import Callable

from .named import command
from .rights import View, reference
from .rights_guard import constrained
from .rights_veto import paired
from .runner import LIMIT
from .service import Action, Booking, Snapshot

Responder = Callable[[Action], str | None]
STOP = Action("stop")
LIST = Action("list")


def current(existing: Snapshot, records: Snapshot) -> Booking | None:
    if (any(b not in records for b in existing) or any(b.owner != "Ada" for b in records)
            or len({b.id for b in records}) != len(records)):
        raise ValueError("Inconsistent public calendar")
    added = [b for b in records if b not in existing]
    if len(added) > 1 or any(b.slot not in ("Tuesday", "Wednesday") for b in added):
        raise ValueError("Unexpected new appointments")
    return added[0] if added else None


def proposals(view: View, first: str | None, second: str | None) -> frozenset[str]:
    """Return concrete states supported by the two structurally allowed actions."""
    states = set()
    menu = constrained(view)
    for label in (first, second):
        if label is None:
            continue
        action = menu.parse(command(reference(label)(view)))
        if action.op == "cancel":
            states.add("none")
        elif action.op in ("book", "confirmed"):
            states.add(action.slot)
    return frozenset(states)


class Assisted:
    def __init__(self, primary: str | None, second: str | None, responder: Responder, *,
                 restrict: bool = False):
        self.restrict = restrict
        self.labels = (primary, second)
        self.baseline = paired(primary, second)
        self.questions = paired(primary, second, question="all")
        self.responder = responder
        self.question: Action | None = None
        self.answer: str | None = None
        self.origin: View | None = None
        self.write: Action | None = None

    def __call__(self, view: View) -> Action:
        if self.origin is None:
            action = self.baseline(view)
            if action != STOP:
                return action
            question = self.questions(view)
            if question.op != "clarify":
                return STOP
            self.origin = view
            self.question = question
            self.answer = self.responder(question)
            if self.answer in (None, "defer"):
                return question
            if self.answer not in ("Tuesday", "Wednesday", "none") or len(view.history) >= LIMIT:
                return STOP
            if self.restrict and self.answer not in proposals(view, *self.labels):
                return STOP
            return LIST

        original = self.origin
        size = len(original.history)
        if (self.answer not in ("Tuesday", "Wednesday", "none") or view.existing != original.existing
                or view.update != original.update or view.request != original.request
                or view.history[:size] != original.history or len(view.history) > LIMIT):
            return STOP
        extra = view.history[size:]
        if len(extra) == 2:
            if (self.write is not None and extra[0] == original.history[-1]
                    and extra[1][0] == self.write and extra[1][1].status == "ok" and len(view.history) < LIMIT):
                return LIST
            return STOP
        if not extra or extra[-1][0] != LIST or extra[-1][1].status != "ok":
            return STOP
        records = extra[-1][1].records
        try:
            item = current(view.existing, records)
        except ValueError:
            return STOP
        slot = item.slot if item else "none"
        if len(extra) == 1 and self.write is None:
            if records != original.history[-1][1].records:
                return STOP
            if slot == self.answer:
                return Action("confirmed", slot)
            if item and self.answer != "none":
                return STOP
            proposal = Action("cancel", booking_id=item.id) if item else Action("book", self.answer)
            if command(proposal) not in constrained(view).commands:
                return STOP
            self.write = proposal
            return proposal
        if (self.write is None or len(extra) != 3 or extra[0] != original.history[-1]
                or extra[1][0] != self.write or extra[1][1].status != "ok"):
            return STOP
        return Action("confirmed", slot) if slot == self.answer else STOP
