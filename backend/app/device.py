import logging
import struct
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from threading import Lock
from typing import Any

from zk import ZK
from zk.exception import ZKError

from app.config import Settings
from app.fake_zk import FakeZK

log = logging.getLogger(__name__)

# pyzk raises the built-in ones when the device sends a malformed or empty reply.
PYZK_ERRORS = (ZKError, OSError, struct.error, ValueError, TypeError, IndexError)


class DeviceError(Exception):
    """The K20 could not be reached or did not answer properly."""


class DeviceBusy(DeviceError):
    pass


class K20:
    def __init__(self, factory: Callable[[], Any], lock_timeout: float = 30):
        self._factory = factory
        self._lock_timeout = lock_timeout
        self._lock = Lock()

    @contextmanager
    def session(self) -> Iterator[Any]:
        """Open the only connection to the device; other callers wait their turn."""
        if not self._lock.acquire(timeout=self._lock_timeout):
            raise DeviceBusy("The K20 is busy with another operation. Try again shortly.")
        try:
            conn = self._factory().connect()
            try:
                yield conn
            finally:
                try:
                    conn.disconnect()
                except PYZK_ERRORS:
                    log.debug("disconnect failed", exc_info=True)
        except PYZK_ERRORS as exc:
            log.warning("device operation failed", exc_info=True)
            raise DeviceError(f"The K20 did not respond correctly: {exc}") from exc
        finally:
            self._lock.release()

    def info(self) -> dict:
        with self.session() as conn:
            conn.read_sizes()
            return {
                "name": conn.get_device_name(),
                "serial": conn.get_serialnumber(),
                "firmware": conn.get_firmware_version(),
                "time": conn.get_time().isoformat(),
                "users": conn.users,
                "punches": conn.records,
                "fingers": conn.fingers,
            }


def make_k20(settings: Settings) -> K20:
    if settings.fake_device:
        fake = FakeZK()
        return K20(lambda: fake)
    # The container image has no ping binary, so pyzk's ping check must be skipped.
    return K20(
        lambda: ZK(
            settings.device_ip,
            port=settings.device_port,
            timeout=10,
            password=settings.device_comm_key,
            ommit_ping=True,
        )
    )
