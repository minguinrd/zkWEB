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
    role TEXT NOT NULL,  -- admin, operator or viewer; the API validates it
    version INTEGER NOT NULL DEFAULT 1  -- raised to end the account's sessions
);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime')),
    username TEXT NOT NULL,  -- text, so that entries outlive the account
    action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sync_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    last_success TEXT,
    last_error TEXT
);
INSERT OR IGNORE INTO sync_state (id) VALUES (1);
"""


# The first version of the table allowed only two roles, and SQLite cannot drop a CHECK.
# Copying the sequence keeps the IDs of deleted accounts from being used again.
UPGRADE_ACCOUNTS = """
BEGIN IMMEDIATE;
CREATE TABLE accounts_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password TEXT NOT NULL,
    role TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1
);
INSERT INTO accounts_new SELECT id, username, password, role, version FROM accounts;
UPDATE sqlite_sequence SET seq = (SELECT seq FROM sqlite_sequence WHERE name = 'accounts')
    WHERE name = 'accounts_new';
DROP TABLE accounts;
ALTER TABLE accounts_new RENAME TO accounts;
COMMIT;
"""


def upgrade(db: sqlite3.Connection) -> None:
    """Bring an older database up to date. Run once at startup."""
    sql = db.execute("SELECT sql FROM sqlite_master WHERE name = 'accounts'").fetchone()[0]
    if "CHECK (role IN" in sql:
        db.executescript(UPGRADE_ACCOUNTS)


def connect_db(path: str) -> sqlite3.Connection:
    # FastAPI may open and use one request's connection on different threads.
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(SCHEMA)
    return db
