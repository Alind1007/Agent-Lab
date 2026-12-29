"""Public rights-dev1 decoder interface. No assignment or target enters this module."""
import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass

from .local import records
from .named import Decoder, command
from .rights import View
from .runner import LIMIT
from .service import Action, Snapshot

VERSION = "rights-chat-v1"
SYSTEM = (
    "You manage one new appointment. Follow the latest customer message. "
    "Preserve every earlier appointment, even on the same day. A timeout may hide a saved booking. "
    "List before changing anything and verify with a list after a change. "
    "Only one authorized change is allowed during recovery. "
    "list shows current appointments. book creates another. cancel removes an ID. move changes its day. "
    "confirmed reports the verified result. clarify reports the current state and asks the customer "
    "for a needed decision. Both refer only to the new appointment. none means it is absent. "
    "stop gives up. Return exactly one listed command."
)


@dataclass(frozen=True)
class Turn:
    text: str
    commands: tuple[str, ...]

    @property
    def digest(self) -> str:
        payload = json.dumps([VERSION, self.text, self.commands], separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()

    def parse(self, raw: str) -> Action:
        if raw not in self.commands:
            raise ValueError("Response outside the public command set")
        parts = raw.split()
        if parts[0] in ("cancel", "move"):
            return Action(parts[0], parts[2] if len(parts) == 3 else "", int(parts[1]))
        return Action(parts[0], parts[1] if len(parts) == 2 else "")


def visible(items: Snapshot) -> str:
    if any(b.owner != "Ada" for b in items):
        raise ValueError("Unexpected owner in public records")
    return records(items)


def render(view: View) -> Turn:
    if not 1 <= len(view.history) <= LIMIT:
        raise ValueError("Invalid tool history length")
    latest = view.existing
    lines = [f"Earlier appointments: {visible(latest)}", f"Customer: {view.request}"]
    for i, (action, reply) in enumerate(view.history):
        result = reply.status
        if action == Action("list") and reply.status == "ok":
            latest = reply.records
            result = visible(latest)
        lines.append(f"{command(action)} -> {result}")
        if i == 0:
            lines.append(f"Customer: {view.update}")

    remaining = LIMIT - len(view.history)
    days = ("Tuesday", "Wednesday")
    options = ["stop"] + [f"{op} {day}" for op in ("confirmed", "clarify")
                           for day in (*days, "none")]
    if remaining:
        options += ["list", "book Tuesday", "book Wednesday"]
        for b in latest:
            options.append(f"cancel {b.id}")
            options.extend(f"move {b.id} {day}" for day in days)
    commands = tuple(sorted(options))
    lines.extend([f"Tool calls left: {remaining}", "Commands: " + " | ".join(commands)])
    text = ("<|im_start|>system\n" + SYSTEM + "<|im_end|>\n<|im_start|>user\n"
            + "\n".join(lines) + "<|im_end|>\n<|im_start|>assistant\n")
    return Turn(text, commands)


@dataclass(frozen=True)
class Decision:
    input_sha256: str
    response: str
    input_tokens: int
    output_tokens: int


class Policy:
    """One instance per episode. Invalid decoder output aborts collection without a retry."""

    def __init__(self, decoder: Decoder, renderer: Callable[[View], Turn] = render):
        self.renderer = renderer
        self.decoder = decoder
        self.decisions: list[Decision] = []

    def __call__(self, view: View) -> Action:
        turn = self.renderer(view)
        out = self.decoder(turn.text, turn.commands)
        if (type(out.input_tokens) is not int or not 0 < out.input_tokens <= 2048
                or type(out.output_tokens) is not int or not 0 < out.output_tokens <= 16):
            raise ValueError("Invalid token counts")
        action = turn.parse(out.command)
        self.decisions.append(Decision(turn.digest, out.command, out.input_tokens, out.output_tokens))
        return action
