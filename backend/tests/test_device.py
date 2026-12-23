from concurrent.futures import ThreadPoolExecutor

import pytest
from zk import ZK

from app.config import load_settings
from app.device import K20, DeviceBusy, DeviceError
from app.fake_zk import FakeZK


def test_info_reports_device_counts(k20):
    info = k20.info()
    assert (info["users"], info["punches"]) == (3, 20)


def test_offline_becomes_device_error(k20, fake):
    fake.offline = True
    with pytest.raises(DeviceError):
        k20.info()


def test_second_session_is_busy(fake):
    k20 = K20(lambda: fake, lock_timeout=0.05)
    with k20.session(), ThreadPoolExecutor() as pool:
        with pytest.raises(DeviceBusy):
            pool.submit(k20.info).result()


def test_lock_released_after_error(k20, fake):
    fake.offline = True
    with pytest.raises(DeviceError):
        k20.info()
    fake.offline = False
    assert k20.info()["users"] == 3


def test_disconnect_failure_is_ignored(k20, fake, monkeypatch):
    def fail():
        raise OSError("gone")

    monkeypatch.setattr(fake, "disconnect", fail)
    assert k20.info()["users"] == 3


def test_fake_only_offers_methods_pyzk_has():
    public = {n for n in vars(FakeZK) if not n.startswith("_")}
    assert {n for n in public if not hasattr(ZK, n)} == set()


def test_short_admin_password_rejected(monkeypatch):
    monkeypatch.setenv("FAKE_DEVICE", "1")
    monkeypatch.setenv("SESSION_SECRET", "x" * 32)
    monkeypatch.setenv("ADMIN_PASSWORD", "short")
    with pytest.raises(ValueError):
        load_settings()


def test_real_device_needs_ip(monkeypatch):
    monkeypatch.setenv("FAKE_DEVICE", "0")
    monkeypatch.delenv("DEVICE_IP", raising=False)
    monkeypatch.setenv("SESSION_SECRET", "x" * 32)
    monkeypatch.setenv("ADMIN_PASSWORD", "long enough password")
    with pytest.raises(ValueError, match="DEVICE_IP"):
        load_settings()


@pytest.fixture
def valid_env(monkeypatch):
    monkeypatch.setenv("FAKE_DEVICE", "1")
    monkeypatch.setenv("SESSION_SECRET", "x" * 32)
    monkeypatch.setenv("ADMIN_PASSWORD", "long enough password")


@pytest.mark.parametrize(
    "value,expected", [("", ()), ("7-9, 13-15", ((7, 9), (13, 15))), ("0-24", ((0, 24),))]
)
def test_quiet_hours_setting(valid_env, monkeypatch, value, expected):
    monkeypatch.setenv("QUIET_HOURS", value)
    assert load_settings().quiet_hours == expected


@pytest.mark.parametrize("value", ["9-7", "7", "7-25", "7am-9am", "22-6"])
def test_bad_quiet_hours_are_explained(valid_env, monkeypatch, value):
    monkeypatch.setenv("QUIET_HOURS", value)
    with pytest.raises(ValueError, match="QUIET_HOURS"):
        load_settings()
