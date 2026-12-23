import sqlite3
from datetime import date, timedelta

import pytest

from app.backup import KEEP, backup, last_backup


@pytest.fixture
def folder(settings, tmp_path, db):
    db.execute("INSERT INTO punches VALUES ('1', '2026-01-05T08:00:00', 1, 0)")
    db.commit()
    path = tmp_path / "backups"
    path.mkdir()
    return path


def test_backup_is_a_complete_database(settings, folder):
    assert last_backup(settings) is None
    backup(settings, date(2026, 1, 5))
    copy = sqlite3.connect(folder / "zkweb-2026-01-05.db")
    assert copy.execute("SELECT user_id FROM punches").fetchall() == [("1",)]
    assert last_backup(settings) == date(2026, 1, 5)
    assert [p.name for p in folder.iterdir()] == ["zkweb-2026-01-05.db"]


def test_same_day_backup_is_not_overwritten(settings, folder, db):
    backup(settings, date(2026, 1, 5))
    db.execute("DELETE FROM punches")
    db.commit()
    backup(settings, date(2026, 1, 5))
    copy = sqlite3.connect(folder / "zkweb-2026-01-05.db")
    assert copy.execute("SELECT count(*) FROM punches").fetchone()[0] == 1


def test_old_backups_are_pruned(settings, folder):
    days = [date(2026, 1, 1) + timedelta(days=i) for i in range(KEEP + 3)]
    for day in days:
        backup(settings, day)
    assert sorted(folder.iterdir())[0].name == f"zkweb-{days[3]}.db"
    assert len(list(folder.iterdir())) == KEEP


def test_nothing_is_pruned_after_history_is_lost(settings, folder, db):
    start = date(2026, 1, 1)
    backup(settings, start)
    db.execute("DELETE FROM punches")
    db.commit()
    for i in range(1, KEEP + 5):
        backup(settings, start + timedelta(days=i))
    assert (folder / f"zkweb-{start}.db").exists()


def test_leftover_partial_file_does_not_block(settings, folder):
    (folder / "zkweb.partial").write_text("junk")
    backup(settings, date(2026, 1, 5))
    assert last_backup(settings) == date(2026, 1, 5)


def test_five_backups_are_kept():
    assert KEEP == 5
