import pytest

from app.device import DeviceError
from app.sync import clear_punches, sync


def count(db):
    return db.execute("SELECT count(*) FROM punches").fetchone()[0]


def test_sync_twice_never_duplicates(k20, db):
    assert sync(k20, db) == 20
    assert sync(k20, db) == 0
    assert count(db) == 20


def test_history_survives_device_wipe(k20, fake, db):
    sync(k20, db)
    fake.clear_attendance()
    assert sync(k20, db) == 0
    assert count(db) == 20


def test_incomplete_read_is_kept_but_never_cleared(k20, fake, db):
    fake.drop_records = 5
    with pytest.raises(DeviceError, match="15 of 20"):
        clear_punches(k20, db)
    assert count(db) == 15
    assert fake.records == 20


def test_clear_saves_first(k20, fake, db):
    assert clear_punches(k20, db) == 20
    assert count(db) == 20
    assert fake.records == 0


def test_clear_does_nothing_when_device_reports_no_punches(k20, fake, db, monkeypatch):
    # pyzk also reports 0 records when the size reply is malformed.
    fake.clear_attendance()
    monkeypatch.setattr(fake, "clear_attendance", lambda: pytest.fail("must not clear"))
    assert clear_punches(k20, db) == 0


def test_deleted_person_keeps_name(k20, fake, db):
    sync(k20, db)
    user = fake.get_users()[0]
    fake.delete_user(uid=user.uid)
    sync(k20, db)
    row = db.execute("SELECT name FROM people WHERE user_id=?", (user.user_id,)).fetchone()
    assert row["name"] == user.name


def test_failed_sync_keeps_last_success(k20, fake, db):
    sync(k20, db)
    fake.offline = True
    with pytest.raises(DeviceError):
        sync(k20, db)
    state = db.execute("SELECT * FROM sync_state").fetchone()
    assert state["last_success"] and state["last_error"]
    fake.offline = False
    sync(k20, db)
    assert db.execute("SELECT last_error FROM sync_state").fetchone()[0] is None


def test_terminal_is_unlocked_after_failed_read(k20, fake, db, monkeypatch):
    calls = []
    monkeypatch.setattr(fake, "enable_device", lambda: calls.append("enabled"))
    fake.drop_records = 1
    with pytest.raises(DeviceError):
        sync(k20, db)
    assert calls == ["enabled"]


def test_loop_survives_errors_and_syncs_again(k20, settings, db, monkeypatch):
    import asyncio

    import app.sync as module

    runs = []

    def flaky(*args):
        runs.append(1)
        if len(runs) == 1:
            raise RuntimeError("boom")

    async def run():
        real_sleep = asyncio.sleep
        monkeypatch.setattr(module.asyncio, "sleep", lambda _: real_sleep(0))
        task = asyncio.create_task(module.sync_loop(k20, settings))
        while len(runs) < 3 and not task.done():
            await real_sleep(0.01)
        task.cancel()

    monkeypatch.setattr(module, "sync", flaky)
    asyncio.run(asyncio.wait_for(run(), 5))
    assert len(runs) >= 3


def test_blank_name_on_device_keeps_the_stored_name(k20, fake, db):
    sync(k20, db)
    fake.set_user(uid=1, name="NN-1", user_id="1")  # what pyzk returns for a blank name
    sync(k20, db)
    assert db.execute("SELECT name FROM people WHERE user_id='1'").fetchone()[0] == "Ana Torres"
