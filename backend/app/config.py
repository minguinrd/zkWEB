import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    admin_password: str
    session_secret: str
    device_ip: str = ""
    device_port: int = 4370
    device_comm_key: int = 0
    fake_device: bool = False
    db_path: str = "/data/zkweb.db"
    backup_path: str = "/backups"
    sync_minutes: int = 5
    quiet_hours: tuple[tuple[int, int], ...] = ()

    def __post_init__(self):
        if len(self.admin_password) < 12:
            raise ValueError("ADMIN_PASSWORD must have at least 12 characters")
        if len(self.session_secret) < 32:
            raise ValueError("SESSION_SECRET must have at least 32 characters")
        if not self.fake_device and not self.device_ip:
            raise ValueError("DEVICE_IP is required unless FAKE_DEVICE=1")
        if self.sync_minutes < 1:
            raise ValueError("SYNC_MINUTES must be at least 1")


def parse_quiet_hours(value: str) -> tuple[tuple[int, int], ...]:
    """Parse "7-9,13-15" into pairs of whole hours."""
    windows = []
    for part in filter(None, (p.strip() for p in value.split(","))):
        start, _, end = part.partition("-")
        if not (start.isdecimal() and end.isdecimal() and int(start) < int(end) <= 24):
            raise ValueError(
                f'QUIET_HOURS must look like "7-9,13-15" (24-hour clock, same day), not "{part}"'
            )
        windows.append((int(start), int(end)))
    return tuple(windows)


def load_settings() -> Settings:
    env = os.environ.get
    return Settings(
        admin_password=env("ADMIN_PASSWORD", ""),
        session_secret=env("SESSION_SECRET", ""),
        device_ip=env("DEVICE_IP", ""),
        device_port=int(env("DEVICE_PORT") or 4370),
        device_comm_key=int(env("DEVICE_COMM_KEY") or 0),
        fake_device=env("FAKE_DEVICE", "0") == "1",
        db_path=env("DB_PATH") or "/data/zkweb.db",
        backup_path=env("BACKUP_PATH") or "/backups",
        sync_minutes=int(env("SYNC_MINUTES") or 5),
        quiet_hours=parse_quiet_hours(env("QUIET_HOURS", "")),
    )
