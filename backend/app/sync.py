import asyncio
import logging
import sqlite3
from contextlib import closing
from datetime import datetime
from time import monotonic
from typing import Any

from app.config import Settings
from app.db import connect_db
from app.device import K20, DeviceError

log = logging.getLogger(__name__)


def _save_names(users: list[Any], db: sqlite3.Connection) -> None:
    db.executemany(
        "INSERT INTO people VALUES (?, ?) "
        "ON CONFLICT (user_id) DO UPDATE SET name = excluded.name "
        # pyzk's stand-in for a blank name
        "WHERE excluded.name != 'NN-' || user_id",
        [(u.user_id, u.name) for u in users],
    )


def _copy_punches(conn: Any, db: sqlite3.Connection) -> int:
    """Save everything the device returns, then fail if it returned less than it holds."""
    users = conn.get_users()
    punches = conn.get_attendance()
    dated = [p for p in punches if p.timestamp]
    if len(dated) < len(punches):
        ids = sorted({p.user_id for p in punches if not p.timestamp})
        log.warning("skipped %d punches with impossible dates: %s", len(punches) - len(dated), ids)
    before = db.total_changes
    # shortcut: two punches by one person in the same second count as one.
    db.executemany(
        "INSERT OR IGNORE INTO punches VALUES (?, ?, ?, ?)",
        [(p.user_id, p.timestamp.isoformat(), p.status, p.punch) for p in dated],
    )
    new = db.total_changes - before
    _save_names(users, db)
    db.commit()
    if len(punches) != conn.records:
        raise DeviceError(f"Incomplete read: got {len(punches)} of {conn.records} punches.")
    return new


def _mark_success(db: sqlite3.Connection) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    db.execute("UPDATE sync_state SET last_success = ?, last_error = NULL", (now,))
    db.commit()


def _run(k20: K20, db: sqlite3.Connection, clear: bool) -> tuple[int, int]:
    start = monotonic()
    try:
        # Reading the punches locks the terminal for seconds, so first see if there are any new.
        if not clear and k20.synced_punches is not None:
            with k20.session() as conn:
                users = conn.get_users()
                held = conn.records
            if held == k20.synced_punches:
                _save_names(users, db)
                _mark_success(db)
                return 0, held
        # Locked so that no punch lands between the read and the count or the clear.
        with k20.session(lock_terminal=True) as conn:
            k20.synced_punches = None
            new = _copy_punches(conn, db)
            held = conn.records
            if clear and held:
                conn.clear_attendance()
            k20.synced_punches = 0 if clear else held
    except DeviceError as exc:
        db.execute("UPDATE sync_state SET last_error = ?", (str(exc),))
        db.commit()
        raise
    log.info("synced: %d new of %d punches in %.1f s", new, held, monotonic() - start)
    _mark_success(db)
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


def quiet_seconds(now: datetime, windows: tuple[tuple[int, int], ...]) -> int:
    """Seconds left in the current quiet window, or 0 outside all of them."""
    second = now.hour * 3600 + now.minute * 60 + now.second
    return max(
        (end * 3600 - second for start, end in windows if start <= now.hour < end), default=0
    )


async def sync_loop(k20: K20, settings: Settings) -> None:
    while True:
        if wait := quiet_seconds(datetime.now(), settings.quiet_hours):
            log.info("quiet hours: next sync in %d minutes", wait // 60)
            await asyncio.sleep(wait)
            continue
        try:
            await asyncio.to_thread(_sync_once, k20, settings)
        except DeviceError as exc:
            log.warning("sync failed: %s", exc)
        except Exception:
            log.exception("sync crashed")
        await asyncio.sleep(settings.sync_minutes * 60)
