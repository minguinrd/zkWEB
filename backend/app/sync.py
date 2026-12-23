import asyncio
import logging
import sqlite3
from contextlib import closing
from datetime import datetime
from typing import Any

from app.config import Settings
from app.db import connect_db
from app.device import K20, DeviceError

log = logging.getLogger(__name__)


def _copy_punches(conn: Any, db: sqlite3.Connection) -> int:
    """Save everything the device returns, then fail if it returned less than it holds."""
    users = conn.get_users()
    punches = conn.get_attendance()
    before = db.total_changes
    # shortcut: two punches by one person in the same second count as one.
    db.executemany(
        "INSERT OR IGNORE INTO punches VALUES (?, ?, ?, ?)",
        [(p.user_id, p.timestamp.isoformat(), p.status, p.punch) for p in punches],
    )
    new = db.total_changes - before
    db.executemany(
        "INSERT INTO people VALUES (?, ?) ON CONFLICT (user_id) DO UPDATE SET name = excluded.name",
        [(u.user_id, u.name) for u in users],
    )
    db.commit()
    if len(punches) != conn.records:
        raise DeviceError(f"Incomplete read: got {len(punches)} of {conn.records} punches.")
    return new


def _run(k20: K20, db: sqlite3.Connection, clear: bool) -> tuple[int, int]:
    try:
        with k20.session() as conn:
            # Locked so that no punch lands between the read and the count or the clear.
            conn.disable_device()
            try:
                new = _copy_punches(conn, db)
                held = conn.records
                if clear and held:
                    conn.clear_attendance()
            finally:
                conn.enable_device()
    except DeviceError as exc:
        db.execute("UPDATE sync_state SET last_error = ?", (str(exc),))
        db.commit()
        raise
    now = datetime.now().isoformat(timespec="seconds")
    db.execute("UPDATE sync_state SET last_success = ?, last_error = NULL", (now,))
    db.commit()
    return new, held


def sync(k20: K20, db: sqlite3.Connection) -> int:
    """Copy punches into SQLite; return how many were new."""
    return _run(k20, db, clear=False)[0]


def clear_punches(k20: K20, db: sqlite3.Connection) -> int:
    """Sync, then wipe the device's punches; return how many it held."""
    return _run(k20, db, clear=True)[1]


def _sync_once(k20: K20, settings: Settings) -> None:
    with closing(connect_db(settings.db_path)) as db:
        sync(k20, db)


async def sync_loop(k20: K20, settings: Settings) -> None:
    while True:
        try:
            await asyncio.to_thread(_sync_once, k20, settings)
        except DeviceError as exc:
            log.warning("sync failed: %s", exc)
        except Exception:
            log.exception("sync crashed")
        await asyncio.sleep(settings.sync_minutes * 60)
