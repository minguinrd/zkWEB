"""In-memory stand-in for a pyzk connection, for development and tests."""

from datetime import datetime, timedelta

from zk.attendance import Attendance
from zk.exception import ZKNetworkError
from zk.finger import Finger
from zk.user import User


class FakeZK:
    def __init__(self):
        self.offline = False
        self.drop_records = 0
        self.user_packet_size = 72
        self._clock_offset = timedelta()
        self._users = [
            User(1, "Ana Torres", 14, "", "", "1", 0),
            User(2, "Luis Peña", 0, "4321", "", "2", 1234567),
            User(3, "Marta Ruiz", 0, "", "", "3", 0),
        ]
        self._fingers = [Finger(1, 0, 1, b""), Finger(1, 1, 1, b""), Finger(2, 6, 1, b"")]
        start = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
        self._punches = [
            Attendance(
                str(i % 3 + 1), start - timedelta(days=i // 6 + 1) + timedelta(minutes=i), 1, i % 2
            )
            for i in range(20)
        ]
        self.read_sizes()

    def connect(self):
        if self.offline:
            raise ZKNetworkError("can't reach device")
        return self

    def disconnect(self):
        return True

    def enable_device(self):
        return True

    def disable_device(self):
        return True

    def read_sizes(self):
        self.users = len(self._users)
        self.fingers = len(self._fingers)
        self.records = len(self._punches)
        self.rec_cap = 50000
        return True

    def get_device_name(self):
        return "K20 (simulated)"

    def get_serialnumber(self):
        return "FAKE000001"

    def get_firmware_version(self):
        return "Ver 6.60 (simulated)"

    def get_time(self):
        return datetime.now().replace(microsecond=0) + self._clock_offset

    def set_time(self, timestamp):
        self._clock_offset = timestamp - datetime.now()
        return True

    def restart(self):
        return True

    def get_users(self):
        self.read_sizes()
        self.next_uid = max((u.uid for u in self._users), default=0) + 1
        return list(self._users)

    def get_templates(self):
        return list(self._fingers)

    def set_user(
        self, uid=None, name="", privilege=0, password="", group_id="", user_id="", card=0
    ):
        uid = uid or self.next_uid
        self._users = [u for u in self._users if u.uid != uid]
        self._users.append(
            User(uid, name, privilege, password, group_id, user_id or str(uid), card)
        )
        self._users.sort(key=lambda u: u.uid)
        self.read_sizes()

    def delete_user(self, uid=0, user_id=""):
        self._users = [u for u in self._users if u.uid != uid]
        self._fingers = [f for f in self._fingers if f.uid != uid]
        self.read_sizes()

    def get_attendance(self):
        self.read_sizes()
        return self._punches[: len(self._punches) - self.drop_records]

    def clear_attendance(self):
        self._punches = []
        self.read_sizes()
        return True
