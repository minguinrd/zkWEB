import sqlite3
import time
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.backup import backup
from app.main import create_app

PROTECTED = [
    ("GET", "/api/me"),
    ("GET", "/api/status"),
    ("POST", "/api/sync"),
    ("GET", "/api/users"),
    ("POST", "/api/users"),
    ("PUT", "/api/users/1"),
    ("DELETE", "/api/users/1"),
    ("GET", "/api/people"),
    ("GET", "/api/punches"),
    ("GET", "/api/punches.csv"),
    ("GET", "/api/daily"),
    ("GET", "/api/backups"),
    ("GET", "/api/backups/2026-01-05.db"),
    ("POST", "/api/device/time"),
    ("POST", "/api/device/restart"),
    ("POST", "/api/device/clear-punches"),
]
EVA = {"user_id": "50", "name": "Eva", "card": 0, "pin": "12", "is_admin": False}


@pytest.mark.parametrize("method,path", PROTECTED)
def test_login_required(anon, method, path):
    assert anon.request(method, path).status_code == 401


def test_wrong_password(anon):
    for username in ("admin", "nobody"):
        body = {"username": username, "password": "contraseña"}
        assert anon.post("/api/login", json=body).status_code == 401


def test_logout(client):
    assert client.get("/api/me").status_code == 200
    client.post("/api/logout")
    assert client.get("/api/me").status_code == 401


def test_health_is_public(anon):
    assert anon.get("/api/health").status_code == 200


def test_offline_history_works_and_device_actions_explain(client, fake):
    client.post("/api/sync")
    fake.offline = True
    assert client.get("/api/punches").json()["total"] == 20
    status = client.get("/api/status").json()
    assert status["online"] is False
    assert status["stored_punches"] == 20
    assert status["last_success"]
    response = client.get("/api/users")
    assert response.status_code == 503
    assert response.json()["detail"]


def test_status_online(client):
    status = client.get("/api/status").json()
    assert status["online"] is True
    assert status["device"]["users"] == 3


def test_sync_reports_new(client):
    assert client.post("/api/sync").json() == {"new": 20}
    assert client.post("/api/sync").json() == {"new": 0}


def test_user_lifecycle(client):
    assert client.post("/api/users", json=EVA).status_code == 201
    assert client.post("/api/users", json=EVA).status_code == 409
    edit = {"name": "Eva M", "card": 5, "pin": None, "is_admin": True}
    assert client.put("/api/users/50", json=edit).status_code == 204
    eva = next(u for u in client.get("/api/users").json() if u["user_id"] == "50")
    assert (eva["name"], eva["card"], eva["has_pin"], eva["is_admin"]) == ("Eva M", 5, True, True)
    assert client.delete("/api/users/50").status_code == 204
    assert client.delete("/api/users/50").status_code == 404


@pytest.mark.parametrize(
    "bad",
    [
        {"user_id": "007"},
        {"user_id": "abc"},
        {"name": "   "},
        {"name": "a\u0000b"},
        {"name": "ñ" * 13},
        {"card": -1},
        {"card": 4294967296},
        {"pin": "12a"},
        {"pin": "٣"},
    ],
)
def test_invalid_user_rejected(client, fake, bad):
    assert client.post("/api/users", json=EVA | bad).status_code == 422
    assert len(fake.get_users()) == 3


def test_punches_newest_first_with_names_and_pages(client, db):
    client.post("/api/sync")
    db.executemany(
        "INSERT INTO punches VALUES ('1', ?, 1, 0)",
        [(f"2020-01-01T08:{i:02}:00",) for i in range(40)],
    )
    db.commit()
    first = client.get("/api/punches").json()
    second = client.get("/api/punches", params={"page": 2}).json()
    assert (first["total"], len(first["items"]), len(second["items"])) == (60, 50, 10)
    times = [p["timestamp"] for p in first["items"] + second["items"]]
    assert times == sorted(times, reverse=True)
    assert second["items"][-1]["name"] == "Ana Torres"


def test_to_date_is_inclusive(client, db):
    db.execute("INSERT INTO punches VALUES ('77', '2026-01-05T23:59:00', 1, 0)")
    db.execute("INSERT INTO punches VALUES ('77', '2026-01-06T00:00:00', 1, 0)")
    db.commit()
    params = {"user_id": "77", "from": "2026-01-05", "to": "2026-01-05"}
    assert client.get("/api/punches", params=params).json()["total"] == 1


def test_csv_neutralizes_formulas(client, db):
    db.execute("INSERT INTO people VALUES ('77', '=1+1')")
    db.execute("INSERT INTO punches VALUES ('77', '2026-01-05T08:00:00', 1, 0)")
    db.commit()
    response = client.get("/api/punches.csv", params={"user_id": "77"})
    assert ",'=1+1," in response.text
    assert "attachment" in response.headers["content-disposition"]


def test_people_come_from_history(client, fake):
    client.post("/api/sync")
    fake.offline = True
    assert {"user_id": "2", "name": "Luis Peña"} in client.get("/api/people").json()


def test_clear_needs_exact_word(client, fake):
    assert client.post("/api/device/clear-punches", json={"confirm": "clear"}).status_code == 422
    assert fake.records == 20
    response = client.post("/api/device/clear-punches", json={"confirm": "CLEAR"})
    assert response.json() == {"cleared": 20}
    assert client.get("/api/punches").json()["total"] == 20


def test_clock_and_restart(client, fake, monkeypatch):
    calls = []
    monkeypatch.setattr(fake, "set_time", lambda t: calls.append("time"))
    monkeypatch.setattr(fake, "restart", lambda: calls.append("restart"))
    assert client.post("/api/device/time").status_code == 204
    assert client.post("/api/device/restart").status_code == 204
    assert calls == ["time", "restart"]


def test_app_syncs_on_startup(settings, k20, db):
    with TestClient(create_app(settings, k20)):
        for _ in range(100):
            if db.execute("SELECT count(*) FROM punches").fetchone()[0] == 20:
                return
            time.sleep(0.02)
    pytest.fail("startup sync did not run")


def test_deleted_persons_id_cannot_go_to_someone_else(client):
    client.post("/api/users", json=EVA)
    client.delete("/api/users/50")  # before any sync has stored the name
    response = client.post("/api/users", json=EVA | {"name": "Bob"})
    assert response.status_code == 409
    assert "Eva" in response.json()["detail"]
    assert client.post("/api/users", json=EVA | {"name": "eva"}).status_code == 201


def test_status_reports_memory_and_backup(client, tmp_path, settings):
    status = client.get("/api/status").json()
    assert status["device"]["punch_capacity"] == 50000
    assert (status["last_backup"], status["backup_overdue"]) == (None, True)
    (tmp_path / "backups").mkdir()
    backup(settings, date.today())
    status = client.get("/api/status").json()
    assert (status["last_backup"], status["backup_overdue"]) == (date.today().isoformat(), False)


def test_busy_is_not_reported_as_offline(client, k20, monkeypatch):
    monkeypatch.setattr("app.main.STATUS_WAIT", 0.05)
    with k20.session():
        status = client.get("/api/status").json()
    assert (status["online"], status["busy"]) == (False, True)


def test_backups_can_be_listed_and_downloaded(client, settings, tmp_path):
    client.post("/api/sync")
    folder = tmp_path / "backups"
    assert client.get("/api/backups").json() == []
    folder.mkdir()
    for day in (date(2026, 1, 5), date(2026, 1, 6)):
        backup(settings, day)
    listed = client.get("/api/backups").json()
    assert [b["date"] for b in listed] == ["2026-01-06", "2026-01-05"]
    assert listed[0]["size"] == (folder / "zkweb-2026-01-06.db").stat().st_size

    response = client.get("/api/backups/2026-01-06.db")
    assert 'filename="zkweb-2026-01-06.db"' in response.headers["content-disposition"]
    copy = tmp_path / "downloaded.db"
    copy.write_bytes(response.content)
    assert sqlite3.connect(copy).execute("SELECT count(*) FROM punches").fetchone()[0] == 20


def test_only_backups_can_be_downloaded(client):
    assert client.get("/api/backups/2026-01-07.db").status_code == 404
    assert client.get("/api/backups/..%2Ftest.db").status_code in (404, 422)
    assert client.get("/api/backups/test.db").status_code == 422
