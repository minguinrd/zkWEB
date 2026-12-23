"""The record of who changed what."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from app.device import DeviceError, DeviceNotReached
from app.i18n import UNCONFIRMED


@dataclass
class Entry:
    detail: str


def write(db: sqlite3.Connection, username: str, action: str, detail: str = "") -> None:
    with db:
        db.execute(
            "INSERT INTO activity (username, action, detail) VALUES (?, ?, ?)",
            (username, action, detail),
        )


@contextmanager
def recorded(
    db: sqlite3.Connection, account: sqlite3.Row, action: str, detail: str = ""
) -> Iterator[Entry]:
    """Log the action if the block succeeds; the block may refine entry.detail.

    Refusals and failures to reach the K20 changed nothing and are not logged. After any other
    device error the K20 may have made the change anyway, so those are.
    """
    entry = Entry(detail)
    try:
        yield entry
    except DeviceNotReached:
        raise
    except DeviceError:
        write(db, account["username"], action + UNCONFIRMED, entry.detail)
        raise
    write(db, account["username"], action, entry.detail)
