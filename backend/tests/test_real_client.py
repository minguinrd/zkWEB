import threading

import pytest
from zk import const

from app.device import K20, DeviceError
from app.sync import clear_punches, sync
from app.zk_client import K20Client
from tests.terminal import Terminal


@pytest.fixture
def make():
    terminals = []

    def build(**kwargs):
        terminal = Terminal(**kwargs)
        terminals.append(terminal)
        return terminal, K20(
            lambda: K20Client("127.0.0.1", port=terminal.port, timeout=0.5, ommit_ping=True)
        )

    yield build
    for terminal in terminals:
        terminal.close()


def stored(db):
    return [tuple(r) for r in db.execute("SELECT user_id, timestamp FROM punches ORDER BY 2")]


def test_sync_and_clear_with_real_protocol(make, db):
    terminal, k20 = make()
    assert sync(k20, db) == 4
    assert stored(db)[-1] == ("50", "2026-01-05T09:00:00")
    assert clear_punches(k20, db) == 4
    assert terminal.punches == []
    assert not terminal.locked


def test_short_sizes_reply_never_overwrites_a_user(make, db):
    terminal, k20 = make()
    terminal.short_sizes = True
    with pytest.raises(DeviceError):
        k20.create_user("77", name="New", card=0, pin="", is_admin=False)
    assert terminal.users[1] == ("1", "Ana")
    with pytest.raises(DeviceError):
        sync(k20, db)
    assert db.execute("SELECT last_success FROM sync_state").fetchone()[0] is None


@pytest.mark.parametrize("how", ["fin", "rst"])
def test_dropped_connection_fails_fast_and_unlocks_terminal(make, db, how):
    terminal, k20 = make()
    terminal.hang_up = how
    errors = []

    def run():
        try:
            sync(k20, db)
        except DeviceError as exc:
            errors.append(exc)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(5)
    assert not thread.is_alive()
    assert errors
    assert not terminal.locked


def test_lost_disable_reply_still_unlocks_terminal(make, db):
    terminal, k20 = make()
    terminal.silent_on = const.CMD_DISABLEDEVICE
    with pytest.raises(DeviceError):
        sync(k20, db)
    assert not terminal.locked


def test_eight_byte_records_are_refused(make, db):
    # pyzk guesses the person from the current user list, so history could go to the wrong one.
    terminal, k20 = make(record_size=8)
    with pytest.raises(DeviceError, match="8"):
        clear_punches(k20, db)
    assert stored(db) == []
    assert len(terminal.punches) == 4


def test_unreachable_terminal_gives_a_useful_message(make):
    terminal, k20 = make()
    terminal.close()
    with pytest.raises(DeviceError, match="Could not connect to the K20.*DEVICE_IP"):
        k20.info()


def test_impossible_date_does_not_block_the_rest(make, db):
    terminal, k20 = make()
    february_30 = ((26 * 12 + 1) * 31 + 29) * 86400
    terminal.punches.append((1, february_30))
    assert sync(k20, db) == 4
    assert len(stored(db)) == 4
