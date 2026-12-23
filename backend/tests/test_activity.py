import pytest

from app import accounts

EVA = {"user_id": "50", "name": "Eva", "card": 0, "pin": "4321", "is_admin": False}


@pytest.fixture
def log(client):
    def read():
        items = client.get("/api/activity").json()["items"]
        return [(a["username"], a["action"], a["detail"]) for a in items]

    return read


def test_k20_users(client, log):
    client.post("/api/users", json=EVA)
    client.put("/api/users/50", json=EVA | {"name": "Eva M", "card": 777, "pin": "9876"})
    client.put("/api/users/50", json=EVA | {"name": "Eva M", "card": 777, "pin": None})
    client.delete("/api/users/50")
    entries = log()
    assert entries == [
        ("admin", "Deleted K20 user", "Eva M (50)"),
        ("admin", "Edited K20 user", "Eva M (50): no changes"),
        ("admin", "Edited K20 user", "Eva M (50): name was Eva, card, PIN"),
        ("admin", "Added K20 user", "Eva (50)"),
    ]
    assert not any(secret in str(entries) for secret in ("4321", "9876", "777"))


def test_k20_role_changes_are_spelled_out(client, log):
    body = {"name": "Luis Peña", "card": 1234567, "pin": None}
    client.put("/api/users/2", json=body | {"is_admin": True})
    client.put("/api/users/2", json=body | {"is_admin": False})
    assert [d for _, _, d in log()] == [
        "Luis Peña (2): no longer K20 administrator",
        "Luis Peña (2): now K20 administrator",
    ]


def test_accounts(client, log):
    body = {"username": "olga", "password": "a long password", "role": "viewer"}
    client.post("/api/accounts", json=body)
    account = next(a["id"] for a in client.get("/api/accounts").json() if a["username"] == "olga")
    edit = {"role": "operator", "password": "a newer password"}
    client.put(f"/api/accounts/{account}", json=edit)
    client.delete(f"/api/accounts/{account}")
    assert log() == [
        ("admin", "Deleted account", "olga"),
        ("admin", "Edited account", "olga: role viewer to operator, password"),
        ("admin", "Added account", "olga, viewer"),
    ]


def test_own_password(client, settings, log):
    client.put(
        "/api/me/password", json={"current": settings.admin_password, "new": "a newer password"}
    )
    assert log() == [("admin", "Changed own password", "")]


def test_device_and_backups(client, log, settings, tmp_path):
    from datetime import date

    from app.backup import backup

    (tmp_path / "backups").mkdir()
    backup(settings, date(2026, 1, 5))
    client.post("/api/device/time")
    client.post("/api/device/restart")
    client.post("/api/device/clear-punches", json={"confirm": "CLEAR"})
    client.get("/api/backups/2026-01-05.db")
    assert log() == [
        ("admin", "Downloaded backup", "2026-01-05"),
        ("admin", "Cleared punches from K20", "20 punches"),
        ("admin", "Restarted K20", ""),
        ("admin", "Set K20 clock", ""),
    ]


def test_refused_changes_are_not_logged(client, log):
    client.post("/api/users", json=EVA | {"user_id": "1"})
    client.delete("/api/users/999")
    client.delete("/api/accounts/1")
    client.get("/api/backups/2026-01-05.db")
    assert log() == []


def test_unconfirmed_change_is_logged(client, fake, log, monkeypatch):
    # The K20 may have done it even though its answer was lost.
    def lose_answer(uid):
        raise OSError("timed out")

    monkeypatch.setattr(fake, "delete_user", lose_answer)
    assert client.delete("/api/users/2").status_code == 503
    assert log() == [("admin", "Deleted K20 user (not confirmed by the K20)", "ID 2")]


def test_change_that_never_reached_the_k20_is_not_logged(client, fake, k20, log, monkeypatch):
    fake.offline = True
    assert client.delete("/api/users/2").status_code == 503
    fake.offline = False
    monkeypatch.setattr(k20, "_lock_timeout", 0.05)
    with k20.session():
        assert client.delete("/api/users/2").status_code == 503
    assert log() == []


def test_entries_outlive_the_account_and_have_a_local_time(client, db, log):
    db.execute("INSERT INTO activity (username, action) VALUES ('gone', 'Restarted K20')")
    db.commit()
    entry = client.get("/api/activity").json()["items"][0]
    assert entry["username"] == "gone"
    assert len(entry["at"]) == 19
    assert "T" in entry["at"]


def test_pages(client, db):
    db.executemany(
        "INSERT INTO activity (username, action) VALUES ('a', ?)", [(str(i),) for i in range(60)]
    )
    db.commit()
    first = client.get("/api/activity").json()
    second = client.get("/api/activity", params={"page": 2}).json()
    assert (first["total"], len(first["items"]), len(second["items"])) == (60, 50, 10)
    assert first["items"][0]["action"] == "59"


def test_recovery_command_is_logged(client, settings, log, monkeypatch):
    monkeypatch.setenv("DB_PATH", settings.db_path)
    monkeypatch.setattr(accounts, "getpass", lambda _: "recovered password")
    client.post(
        "/api/accounts", json={"username": "olga", "password": "a long password", "role": "viewer"}
    )
    accounts.main(["olga"])
    assert log()[0] == ("(server command)", "Reset account to administrator", "olga")
