import asyncio
import logging
import os
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

from app.config import Settings
from app.db import connect_db

log = logging.getLogger(__name__)

KEEP = 5
CHECK_SECONDS = 60 * 60


def backup_file(settings: Settings, day: date) -> Path:
    return Path(settings.backup_path) / f"zkweb-{day}.db"


def _files(settings: Settings) -> list[Path]:
    """Finished backups, oldest first."""
    return sorted(Path(settings.backup_path).glob("zkweb-????-??-??.db"))


def _punches(path: Path) -> int:
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as db:
        return db.execute("SELECT count(*) FROM punches").fetchone()[0]


def list_backups(settings: Settings) -> list[dict]:
    """Backups, newest first."""
    return [
        {"date": date.fromisoformat(f.stem.removeprefix("zkweb-")), "size": f.stat().st_size}
        for f in reversed(_files(settings))
    ]


def last_backup(settings: Settings) -> date | None:
    backups = list_backups(settings)
    return backups[0]["date"] if backups else None


def backup(settings: Settings, today: date) -> None:
    """Write today's backup if there is none yet, then drop the oldest beyond KEEP."""
    target = backup_file(settings, today)
    if target.exists():
        return
    partial = target.with_name("zkweb.partial")
    partial.unlink(missing_ok=True)
    with closing(connect_db(settings.db_path)) as db:
        db.execute("VACUUM INTO ?", (str(partial),))
    partial.chmod(0o600)
    os.replace(partial, target)

    files = _files(settings)
    if len(files) <= KEEP:
        return
    # History never shrinks. If it did, the old backups are the good ones: keep them all.
    if _punches(target) < max(_punches(f) for f in files):
        log.error("The history has fewer punches than an older backup; not deleting any backup")
        return
    for old in files[:-KEEP]:
        old.unlink()


async def backup_loop(settings: Settings) -> None:
    while True:
        try:
            await asyncio.to_thread(backup, settings, date.today())
        except Exception:
            log.exception("backup failed")
        await asyncio.sleep(CHECK_SECONDS)
