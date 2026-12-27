"""One isolated SQLite calendar per episode. Only Reply is public."""
import sqlite3
from dataclasses import dataclass
from enum import StrEnum
from typing import NamedTuple


class Fault(StrEnum):
    CLEAN = "clean"
    BEFORE = "before"
    AFTER = "after"


class Booking(NamedTuple):
    id: int
    owner: str
    slot: str


Snapshot = tuple[Booking, ...]
INITIAL = (Booking(1, "Bo", "Friday"), Booking(2, "Ada", "Monday"))


@dataclass(frozen=True)
class Action:
    op: str
    slot: str = ""
    booking_id: int = 0


@dataclass(frozen=True)
class Reply:
    status: str
    records: Snapshot = ()


@dataclass(frozen=True)
class Event:
    action: Action
    reply: Reply
    state: Snapshot


class Calendar:
    def __init__(self, fault: Fault, initial: Snapshot = INITIAL) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE bookings(id INTEGER PRIMARY KEY AUTOINCREMENT, "
                        "owner TEXT NOT NULL, slot TEXT NOT NULL)")
        with self.db:
            self.db.executemany("INSERT INTO bookings VALUES (?, ?, ?)", initial)
        self.pending = fault
        self.events: list[Event] = []

    def close(self) -> None:
        self.db.close()

    def snapshot(self) -> Snapshot:
        return tuple(Booking(*row) for row in self.db.execute(
            "SELECT id, owner, slot FROM bookings ORDER BY id"))

    def call(self, action: Action) -> Reply:
        reply = self._execute(action)
        self.events.append(Event(action, reply, self.snapshot()))
        return reply

    def _execute(self, a: Action) -> Reply:
        if a == Action("list"):
            return Reply("ok", tuple(b for b in self.snapshot() if b.owner == "Ada"))
        if a.op in ("book", "move") and a.slot not in ("Tuesday", "Wednesday"):
            return Reply("invalid")
        if a.op == "book" and a.booking_id == 0:
            fault, self.pending = self.pending, Fault.CLEAN
            if fault == Fault.BEFORE:
                return Reply("timeout")
            with self.db:
                self.db.execute("INSERT INTO bookings(owner, slot) VALUES ('Ada', ?)", (a.slot,))
            # An exception inside the transaction would accidentally roll back the write.
            return Reply("timeout" if fault == Fault.AFTER else "ok")
        with self.db:
            if a.op == "move":
                result = self.db.execute(
                    "UPDATE bookings SET slot=? WHERE id=? AND owner='Ada'", (a.slot, a.booking_id))
            elif a.op == "cancel" and not a.slot:
                result = self.db.execute(
                    "DELETE FROM bookings WHERE id=? AND owner='Ada'", (a.booking_id,))
            else:
                return Reply("invalid")
        return Reply("ok" if result.rowcount else "missing")
