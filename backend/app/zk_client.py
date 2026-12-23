from struct import unpack

from zk import ZK
from zk.const import CMD_ATTLOG_RRQ
from zk.exception import ZKErrorResponse, ZKNetworkError


class K20Client(ZK):
    """pyzk 0.9, except that bad replies raise instead of passing as empty or wrong data."""

    def read_sizes(self):
        result = super().read_sizes()
        # On a short reply pyzk leaves every count at 0, which looks like an empty device.
        if not self.users_cap or not self.rec_cap:
            raise ZKErrorResponse("incomplete memory report")
        return result

    def read_with_buffer(self, command, fct=0, ext=0):
        data, size = super().read_with_buffer(command, fct, ext)
        if command == CMD_ATTLOG_RRQ and self.records and size >= 4:
            record_size = unpack("<I", data[:4])[0] / self.records
            # 8-byte records hold no person ID: pyzk guesses it from the current users, so the
            # punches of deleted people would go to someone else. Any other size is garbage.
            if record_size not in (16, 40):
                raise ZKErrorResponse(f"unsupported punch format ({record_size:g}-byte records)")
        return data, size

    # Overrides pyzk's private method, where one impossible date makes the whole log unreadable.
    def _ZK__decode_time(self, t):  # noqa: N802
        try:
            return super()._ZK__decode_time(t)
        except ValueError:
            return None

    # Overrides pyzk's private method, which loops forever once the terminal hangs up.
    def _ZK__recieve_raw_data(self, size):  # noqa: N802
        data = b""
        while len(data) < size:
            part = self._ZK__sock.recv(size - len(data))
            if not part:
                raise ZKNetworkError("connection closed by the terminal")
            data += part
        return data
