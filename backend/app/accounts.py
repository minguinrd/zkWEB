"""Accounts for people who use this app. Not the K20's own users.

Run as a command to regain access: python -m app.accounts USERNAME
"""

import hashlib
import hmac
import os
import sqlite3
import sys
from contextlib import closing
from getpass import getpass

from app import activity
from app.db import connect_db

MIN_PASSWORD = 12
SCRYPT_N = 2**15  # changing it invalidates every stored password


class AccountError(Exception):
    pass


class AccountNotFound(Exception):
    pass


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=8, p=1, maxmem=2**26)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    return f"{salt.hex()}:{_scrypt(password, salt).hex()}"


def matches(password: str, stored: str) -> bool:
    salt, digest = map(bytes.fromhex, stored.split(":"))
    return hmac.compare_digest(_scrypt(password, salt), digest)


# Checked for unknown usernames, so that a login takes as long whether or not the name exists.
NOBODY = hash_password(os.urandom(16).hex())


def ensure_admin(db: sqlite3.Connection, password: str) -> None:
    """Create the first account, "admin", if there are none."""
    with db:
        db.execute(
            "INSERT INTO accounts (username, password, role) SELECT 'admin', ?, 'admin' "
            "WHERE NOT EXISTS (SELECT 1 FROM accounts)",
            (hash_password(password),),
        )


def log_in(db: sqlite3.Connection, username: str, password: str) -> sqlite3.Row | None:
    account = db.execute("SELECT * FROM accounts WHERE username = ?", (username,)).fetchone()
    ok = matches(password, account["password"] if account else NOBODY)
    return account if ok else None


def get(db: sqlite3.Connection, account_id: int) -> sqlite3.Row:
    row = db.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    if not row:
        raise AccountNotFound("That account no longer exists.")
    return row


def list_accounts(db: sqlite3.Connection) -> list[dict]:
    rows = db.execute("SELECT id, username, role FROM accounts ORDER BY username")
    return [dict(r) for r in rows]


def create(db: sqlite3.Connection, username: str, password: str, role: str) -> None:
    try:
        with db:
            db.execute(
                "INSERT INTO accounts (username, password, role) VALUES (?, ?, ?)",
                (username, hash_password(password), role),
            )
    except sqlite3.IntegrityError as exc:
        raise AccountError(f"The username {username} is already taken.") from exc


def set_password(db: sqlite3.Connection, account_id: int, password: str) -> int:
    """Change the password, end every session of the account, and return its new version."""
    with db:
        row = db.execute(
            "UPDATE accounts SET password = ?, version = version + 1 WHERE id = ? "
            "RETURNING version",
            (hash_password(password), account_id),
        ).fetchone()
    if not row:
        raise AccountNotFound("That account no longer exists.")
    return row["version"]


def _change(db: sqlite3.Connection, sql: str, params: tuple) -> None:
    """Run one change to an account, unless it would leave no administrator."""
    with db:
        if not db.execute(sql, params).rowcount:
            raise AccountNotFound("That account no longer exists.")
        if not db.execute("SELECT 1 FROM accounts WHERE role = 'admin'").fetchone():
            raise AccountError("This is the only administrator. Make someone else one first.")


def set_role(db: sqlite3.Connection, account_id: int, role: str) -> None:
    _change(db, "UPDATE accounts SET role = ? WHERE id = ?", (role, account_id))


def delete(db: sqlite3.Connection, account_id: int) -> None:
    _change(db, "DELETE FROM accounts WHERE id = ?", (account_id,))


def main(args: list[str]) -> None:
    if len(args) != 1:
        sys.exit("Usage: python -m app.accounts USERNAME")
    password = getpass(f"New password for {args[0]}: ")
    if len(password) < MIN_PASSWORD:
        sys.exit(f"The password must have at least {MIN_PASSWORD} characters.")
    with closing(connect_db(os.environ["DB_PATH"])) as db:
        row = db.execute("SELECT id FROM accounts WHERE username = ?", args).fetchone()
        if row:
            set_password(db, row["id"], password)
            set_role(db, row["id"], "admin")
        else:
            create(db, args[0], password, "admin")
        activity.write(db, "(server command)", "Reset account to administrator", args[0])
    print(f"{args[0]} is an administrator with the new password.")


if __name__ == "__main__":
    main(sys.argv[1:])
