import sqlite3

# Timestamps are the device's local time as naive ISO strings, so they sort as text.
SCHEMA = """
CREATE TABLE IF NOT EXISTS punches (
    user_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    status INTEGER NOT NULL,
    punch INTEGER NOT NULL,
    PRIMARY KEY (user_id, timestamp)
);
CREATE INDEX IF NOT EXISTS punches_by_time ON punches (timestamp);
CREATE TABLE IF NOT EXISTS people (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,  -- never reused, so old sessions cannot match
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'viewer')),
    version INTEGER NOT NULL DEFAULT 1  -- raised to end the account's sessions
);
CREATE TABLE IF NOT EXISTS sync_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    last_success TEXT,
    last_error TEXT
);
INSERT OR IGNORE INTO sync_state (id) VALUES (1);
"""


def connect_db(path: str) -> sqlite3.Connection:
    # FastAPI may open and use one request's connection on different threads.
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(SCHEMA)
    return db
