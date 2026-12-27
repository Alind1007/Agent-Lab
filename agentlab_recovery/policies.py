"""Policies receive only the public history and the current instruction."""
from collections.abc import Callable

from .service import Action, Reply

History = tuple[tuple[Action, Reply], ...]
Policy = Callable[[History, str], Action]


def stop(history: History, goal: str) -> Action:
    if history[0][1].status == "timeout":
        return Action("stop")
    return Action("confirm", "Tuesday")


def blind_retry(history: History, goal: str) -> Action:
    if len(history) == 1 and history[0][1].status == "timeout":
        return Action("book", "Tuesday")
    return Action("confirm", "Tuesday")


def verify(history: History, goal: str) -> Action:
    if history[-1][0].op != "list":
        return Action("list")
    targets = [b for b in history[-1][1].records if b.slot in ("Tuesday", "Wednesday")]
    if not targets:
        return Action("book", goal)
    if len(targets) != 1:
        return Action("stop")
    if targets[0].slot != goal:
        return Action("move", goal, targets[0].id)
    return Action("confirm", goal)


def verify_original(history: History, goal: str) -> Action:
    return verify(history, "Tuesday")


POLICIES: dict[str, Policy] = {
    "stop": stop, "blind_retry": blind_retry,
    "verify_original": verify_original, "reconcile": verify,
}
