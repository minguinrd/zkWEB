import logging
import struct
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from threading import Lock
from typing import Any

from zk.const import USER_ADMIN, USER_DEFAULT
from zk.exception import ZKError

from app.config import Settings
from app.fake_zk import FakeZK
from app.zk_client import K20Client

log = logging.getLogger(__name__)

# pyzk raises the built-in ones when the device sends a malformed or empty reply.
PYZK_ERRORS = (ZKError, OSError, struct.error, ValueError, TypeError, IndexError)


class DeviceError(Exception):
    """The K20 could not be reached or did not answer properly."""


class DeviceNotReached(DeviceError):
    """No session was opened, so nothing on the K20 changed."""


class DeviceBusy(DeviceNotReached):
    pass


class UserExists(Exception):
    pass


class UserNotFound(Exception):
    pass


class InvalidUser(Exception):
    pass


class ProtectedUser(Exception):
    pass


def _users(conn: Any) -> list[Any]:
    """pyzk returns [] on a bad reply; writing after that would overwrite slot 1."""
    users = conn.get_users()
    if len(users) != conn.users:
        raise DeviceError(f"Incomplete read: got {len(users)} of {conn.users} users.")
    return users


def _find(conn: Any, user_id: str) -> Any:
    for user in _users(conn):
        if user.user_id == user_id:
            return user
    raise UserNotFound(f"No user with ID {user_id} on the K20.")


def _check_ordinary(user: Any) -> None:
    if user.privilege != USER_DEFAULT:
        raise ProtectedUser(f"{user.name} has a special role on the K20. Ask an administrator.")


def _check_lengths(conn: Any, name: str, pin: str) -> None:
    """pyzk cuts long values silently. Call after get_users(), which detects the format."""
    name_bytes, pin_digits = (8, 5) if conn.user_packet_size == 28 else (24, 8)
    if len(name.encode()) > name_bytes:
        raise InvalidUser(
            f"Name is too long: this K20 stores {name_bytes} bytes, and accented letters use 2."
        )
    if len(pin) > pin_digits:
        raise InvalidUser(f"PIN is too long: this K20 stores {pin_digits} digits.")


class K20:
    def __init__(self, factory: Callable[[], Any], lock_timeout: float = 30):
        self._factory = factory
        self._lock_timeout = lock_timeout
        self._lock = Lock()
        # Punches the terminal held at the last full sync; None forces a full one.
        self.synced_punches: int | None = None

    @contextmanager
    def session(self, lock_terminal: bool = False, wait: float | None = None) -> Iterator[Any]:
        """Open the only connection to the device; other callers wait their turn.

        lock_terminal stops people from punching until the session ends. wait overrides how many
        seconds to queue for the device.
        """
        if not self._lock.acquire(timeout=self._lock_timeout if wait is None else wait):
            raise DeviceBusy("The K20 is busy with another operation. Try again shortly.")
        try:
            try:
                conn = self._factory().connect()
            except PYZK_ERRORS as exc:
                raise DeviceNotReached(
                    f"Could not connect to the K20 ({exc}). Check that it is on and that "
                    "DEVICE_IP and DEVICE_COMM_KEY are right."
                ) from exc
            try:
                if lock_terminal:
                    conn.disable_device()
                yield conn
            finally:
                if lock_terminal:
                    self._unlock_terminal(conn)
                try:
                    conn.disconnect()
                except PYZK_ERRORS:
                    log.debug("disconnect failed", exc_info=True)
        except PYZK_ERRORS as exc:
            log.warning("device operation failed", exc_info=True)
            raise DeviceError(f"The K20 did not respond correctly: {exc}") from exc
        finally:
            self._lock.release()

    def _unlock_terminal(self, conn: Any) -> None:
        """Unlock, over a new connection if this one died. Never hides the session's result."""
        try:
            conn.enable_device()
            return
        except PYZK_ERRORS:
            log.warning("unlock failed, reconnecting to try again")
        try:
            fresh = self._factory().connect()
            fresh.enable_device()
            fresh.disconnect()
        except PYZK_ERRORS:
            log.error("The K20 may still be locked; the next sync will unlock it", exc_info=True)

    def info(self, wait: float | None = None) -> dict:
        with self.session(wait=wait) as conn:
            time = conn.get_time()
            conn.read_sizes()
            return {
                "name": conn.get_device_name(),
                "serial": conn.get_serialnumber(),
                "firmware": conn.get_firmware_version(),
                "time": time.isoformat() if time else None,
                "users": conn.users,
                "punches": conn.records,
                "punch_capacity": conn.rec_cap,
                "fingers": conn.fingers,
            }

    def list_users(self) -> list[dict]:
        with self.session() as conn:
            users = _users(conn)
            templates = conn.get_templates()
        fingers: dict[int, list[int]] = {}
        for template in templates:
            fingers.setdefault(template.uid, []).append(template.fid)
        return [
            {
                "user_id": u.user_id,
                "name": u.name,
                "card": u.card,
                "is_admin": u.privilege == USER_ADMIN,
                "has_pin": bool(u.password),
                # set_user() can only write the two roles above.
                "other_role": u.privilege not in (USER_ADMIN, USER_DEFAULT),
                "fingers": sorted(fingers.get(u.uid, [])),
            }
            for u in users
        ]

    def create_user(self, user_id: str, name: str, card: int, pin: str, is_admin: bool) -> None:
        with self.session() as conn:
            if any(u.user_id == user_id for u in _users(conn)):
                raise UserExists(f"ID {user_id} is already in use on the K20.")
            _check_lengths(conn, name, pin)
            conn.set_user(
                uid=conn.next_uid,
                name=name,
                privilege=USER_ADMIN if is_admin else USER_DEFAULT,
                password=pin,
                user_id=user_id,
                card=card,
            )

    def update_user(
        self,
        user_id: str,
        name: str,
        card: int,
        pin: str | None,
        is_admin: bool,
        ordinary_only: bool = False,
    ) -> list[str]:
        """Update a user; pin=None keeps the current PIN and "" removes it.

        Returns what changed, in words, without PINs or card numbers.

        ordinary_only refuses users with a special role on the K20.
        """
        with self.session() as conn:
            user = _find(conn, user_id)
            if ordinary_only:
                _check_ordinary(user)
            password = user.password if pin is None else pin
            _check_lengths(conn, name, password)
            conn.set_user(
                uid=user.uid,
                name=name,
                privilege=USER_ADMIN if is_admin else USER_DEFAULT,
                password=password,
                group_id=user.group_id,
                user_id=user_id,
                card=card,
            )
            was_admin = user.privilege == USER_ADMIN
            changes = {
                f"name was {user.name}": name != user.name,
                "card": card != user.card,
                "PIN": password != user.password,
                "now K20 administrator": is_admin and not was_admin,
                "no longer K20 administrator": was_admin and not is_admin,
                "special role removed": user.privilege not in (USER_ADMIN, USER_DEFAULT),
            }
            return [text for text, changed in changes.items() if changed]

    def delete_user(self, user_id: str, ordinary_only: bool = False) -> str:
        """Delete a user and return their name."""
        with self.session() as conn:
            user = _find(conn, user_id)
            if ordinary_only:
                _check_ordinary(user)
            conn.delete_user(uid=user.uid)
            return user.name


def make_k20(settings: Settings) -> K20:
    if settings.fake_device:
        fake = FakeZK()
        return K20(lambda: fake)
    # The container image has no ping binary, so pyzk's ping check must be skipped.
    return K20(
        lambda: K20Client(
            settings.device_ip,
            port=settings.device_port,
            timeout=10,
            password=settings.device_comm_key,
            ommit_ping=True,
        )
    )
