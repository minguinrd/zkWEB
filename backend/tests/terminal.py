"""A scripted terminal that speaks pyzk's TCP protocol, to test the real client and its failures."""

import socket
import struct
import threading

from zk import const

OK = const.CMD_ACK_OK


def encode_time(day, hour, minute):
    """A time in January 2026, in the device's format."""
    return ((26 * 12) * 31 + day - 1) * 86400 + (hour * 60 + minute) * 60


class Terminal:
    def __init__(self, record_size=40):
        self.users = {1: ("1", "Ana"), 4: ("50", "Eva")}
        self.punches = [(1, encode_time(5, 8, m)) for m in range(3)] + [(4, encode_time(5, 9, 0))]
        self.record_size = record_size
        self.locked = False
        self.short_sizes = False
        self.silent_on = None  # command that is executed but never answered
        self.hang_up = None  # "fin" or "rst" in the middle of the punches
        self._server = socket.create_server(("127.0.0.1", 0))
        self.port = self._server.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def close(self):
        self._server.close()

    def _accept(self):
        while True:
            try:
                conn, _ = self._server.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _record(self, uid, time):
        if self.record_size == 8:
            return struct.pack("<HBIB", uid, 1, time, 0)
        user_id = self.users[uid][0].encode()
        return struct.pack("<H24sBIB8s", uid, user_id, 1, time, 0, b"")

    def _table(self, command):
        if command == const.CMD_ATTLOG_RRQ:
            body = b"".join(self._record(*p) for p in self.punches)
        elif command == const.CMD_USERTEMP_RRQ:
            body = b"".join(
                struct.pack(
                    "<HB8s24sIx7sx24s", uid, 0, b"", name.encode(), 0, b"", user_id.encode()
                )
                for uid, (user_id, name) in self.users.items()
            )
        else:
            body = b""
        return struct.pack("<I", len(body)) + body

    def _serve(self, conn):
        def reply(code, data=b"", claimed=None):
            packet = struct.pack("<4H", code, 0, 7, reply_id) + data
            conn.sendall(struct.pack("<HHI", 0x5050, 0x7D82, claimed or len(packet)) + packet)

        while True:
            try:
                top = conn.recv(8, socket.MSG_WAITALL)
                if len(top) < 8:
                    return
                packet = conn.recv(struct.unpack("<HHI", top)[2], socket.MSG_WAITALL)
            except OSError:
                return
            command, _, _, reply_id = struct.unpack("<4H", packet[:8])
            data = packet[8:]
            if command == const.CMD_DISABLEDEVICE:
                self.locked = True
            elif command == const.CMD_ENABLEDEVICE:
                self.locked = False
            elif command == const.CMD_CLEAR_ATTLOG:
                self.punches = []
            elif command == const.CMD_USER_WRQ:
                uid, _, _, name, _, _, user_id = struct.unpack("<HB8s24sIx7sx24s", data)
                self.users[uid] = (user_id.strip(b"\0").decode(), name.strip(b"\0").decode())

            if command == self.silent_on:
                self.silent_on = None
            elif command == const.CMD_GET_FREE_SIZES:
                fields = [0] * 20
                fields[4], fields[8] = len(self.users), len(self.punches)
                fields[15], fields[16] = 1000, 50000
                reply(OK, struct.pack("20i", *fields)[: 40 if self.short_sizes else 80])
            elif command == 1503:
                table = struct.unpack("<bhii", data)[1]
                body = self._table(table)
                if table == const.CMD_ATTLOG_RRQ and self.hang_up:
                    reply(const.CMD_DATA, body[:10], claimed=8 + len(body))
                    if self.hang_up == "rst":
                        linger = struct.pack("ii", 1, 0)
                        conn.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, linger)
                    conn.close()
                    return
                reply(const.CMD_DATA, body)
            else:
                reply(OK)
