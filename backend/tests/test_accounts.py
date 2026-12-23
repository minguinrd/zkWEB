import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.accounts import hash_password
from app.main import create_app

PASSWORD = "a long viewer password"
VIEWER_MAY = {
    ("GET", "/api/me"),
    ("PUT", "/api/me/password"),
    ("GET", "/api/status"),
    ("GET", "/api/people"),
    ("GET", "/api/punches"),
    ("GET", "/api/daily"),
    ("GET", "/api/{report}.{ext}"),
}
OPERATOR_MAY = VIEWER_MAY | {
    ("POST", "/api/sync"),
    ("GET", "/api/users"),
    ("POST", "/api/users"),
    ("PUT", "/api/users/{user_id}"),
    ("DELETE", "/api/users/{user_id}"),
}
PUBLIC = {("GET", "/api/health"), ("POST", "/api/login"), ("POST", "/api/logout")}


def add(client, username="vera", role="viewer", password=PASSWORD):
    body = {"username": username, "password": password, "role": role}
    return client.post("/api/accounts", json=body)


def login(app, username="vera", password=PASSWORD):
    other = TestClient(app)
    response = other.post("/api/login", json={"username": username, "password": password})
    return other, response.status_code


def ids(client):
    return {a["username"]: a["id"] for a in client.get("/api/accounts").json()}


@pytest.fixture
def viewer(client):
    assert add(client).status_code == 201
    other, status = login(client.app)
    assert status == 204
    return other


@pytest.fixture
def operator(client):
    add(client, "olga", "operator")
    other, status = login(client.app, "olga")
    assert status == 204
    return other


def test_every_route_has_the_right_access(client, viewer, operator):
    spec = client.get("/openapi.json").json()["paths"]
    routes = {(m.upper(), path) for path, methods in spec.items() for m in methods}
    assert OPERATOR_MAY | PUBLIC < routes
    stranger = TestClient(client.app)
    for method, path in routes - PUBLIC:
        url = path.format(user_id="1", account_id="1", day="2026-01-05", report="daily", ext="csv")
        assert stranger.request(method, url).status_code == 401, (method, path)
        for who, allowed in ((viewer, VIEWER_MAY), (operator, OPERATOR_MAY)):
            if (method, path) == ("DELETE", "/api/users/{user_id}") and who is operator:
                url = "/api/users/999"  # user 1 is a K20 administrator, refused for another reason
            denied = who.request(method, url).status_code == 403
            assert denied == ((method, path) not in allowed), (method, path)


def test_me_and_first_admin(client):
    assert client.get("/api/me").json() == {"username": "admin", "role": "admin"}


def test_first_admin_is_created_only_once(client, settings, k20):
    client.put(
        "/api/me/password",
        json={"current": settings.admin_password, "new": "another long password"},
    )
    app = create_app(settings, k20)  # a restart
    assert login(app, "admin", settings.admin_password)[1] == 401
    assert login(app, "admin", "another long password")[1] == 204


def test_usernames_ignore_case_and_are_unique(client):
    assert add(client, "Vera").status_code == 201
    assert add(client, "vera").status_code == 409
    assert login(client.app, "VERA")[1] == 204


def test_passwords_are_not_stored_or_returned(client, db):
    add(client)
    stored = db.execute("SELECT password FROM accounts").fetchall()
    assert all(PASSWORD not in row[0] for row in stored)
    assert all(set(a) == {"id", "username", "role"} for a in client.get("/api/accounts").json())


@pytest.mark.parametrize("bad", [{"password": "short"}, {"username": "a b"}, {"role": "owner"}])
def test_invalid_account_rejected(client, bad):
    body = {"username": "vera", "password": PASSWORD, "role": "viewer"} | bad
    assert client.post("/api/accounts", json=body).status_code == 422


def test_role_change_applies_at_once(client, viewer):
    account = ids(client)["vera"]
    assert client.put(f"/api/accounts/{account}", json={"role": "admin"}).status_code == 204
    assert viewer.get("/api/accounts").status_code == 200


def test_password_reset_ends_their_sessions(client, viewer):
    account = ids(client)["vera"]
    body = {"role": "viewer", "password": "the replacement password"}
    assert client.put(f"/api/accounts/{account}", json=body).status_code == 204
    assert viewer.get("/api/me").status_code == 401
    assert login(client.app)[1] == 401
    assert login(client.app, password="the replacement password")[1] == 204


def test_deleted_account_is_out_at_once(client, viewer):
    assert client.delete(f"/api/accounts/{ids(client)['vera']}").status_code == 204
    assert viewer.get("/api/me").status_code == 401
    add(client, "newcomer")  # must not inherit the old session
    assert viewer.get("/api/me").status_code == 401


def test_last_admin_cannot_be_removed_or_demoted(client, viewer):
    admin = ids(client)["admin"]
    assert client.delete(f"/api/accounts/{admin}").status_code == 409
    assert client.put(f"/api/accounts/{admin}", json={"role": "viewer"}).status_code == 409
    assert client.get("/api/me").json()["role"] == "admin"
    add(client, "second", "admin")
    assert client.delete(f"/api/accounts/{admin}").status_code == 204


def test_missing_account(client):
    assert client.delete("/api/accounts/999").status_code == 404
    assert client.put("/api/accounts/999", json={"role": "viewer"}).status_code == 404


def test_change_own_password(client, viewer):
    other_device, _ = login(client.app)
    wrong = {"current": "not my password", "new": "brand new password"}
    assert viewer.put("/api/me/password", json=wrong).status_code == 422
    right = {"current": PASSWORD, "new": "brand new password"}
    assert viewer.put("/api/me/password", json=right).status_code == 204
    assert viewer.get("/api/me").status_code == 200
    assert other_device.get("/api/me").status_code == 401


def test_recovery_command_restores_an_admin(client, settings, db, monkeypatch):
    from app import accounts

    monkeypatch.setenv("DB_PATH", settings.db_path)
    monkeypatch.setattr(accounts, "getpass", lambda _: "recovered password")
    add(client)
    accounts.main(["vera"])
    recovered, status = login(client.app, password="recovered password")
    assert status == 204
    assert recovered.get("/api/me").json()["role"] == "admin"
    accounts.main(["brandnew"])
    assert login(client.app, "brandnew", "recovered password")[1] == 204


def test_operator_manages_ordinary_k20_users(operator):
    new = {"user_id": "50", "name": "Eva", "card": 0, "pin": "12", "is_admin": False}
    assert operator.post("/api/users", json=new).status_code == 201
    edit = {"name": "Eva M", "card": 5, "pin": None, "is_admin": False}
    assert operator.put("/api/users/50", json=edit).status_code == 204
    assert operator.delete("/api/users/50").status_code == 204


def test_operator_cannot_gain_power_on_the_k20(operator, fake):
    fake._users[2].privilege = 6  # another special role
    before = [vars(u).copy() for u in fake.get_users()]
    new = {"user_id": "50", "name": "Eva", "card": 0, "pin": "12", "is_admin": True}
    assert operator.post("/api/users", json=new).status_code == 403
    promote = {"name": "Luis", "card": 0, "pin": None, "is_admin": True}
    assert operator.put("/api/users/2", json=promote).status_code == 403
    steal = {"name": "Ana Torres", "card": 0, "pin": "1111", "is_admin": False}
    for special in ("1", "3"):
        assert operator.put(f"/api/users/{special}", json=steal).status_code == 403
        assert operator.delete(f"/api/users/{special}").status_code == 403
    assert [vars(u) for u in fake.get_users()] == before


def test_database_from_before_operators_is_upgraded(settings, k20):
    old = sqlite3.connect(settings.db_path)
    old.executescript("""
        CREATE TABLE accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('admin', 'viewer')),
            version INTEGER NOT NULL DEFAULT 1
        );
    """)
    row = ("admin", hash_password("the old password"), "admin", 4)
    old.execute("INSERT INTO accounts (username, password, role, version) VALUES (?,?,?,?)", row)
    old.execute("INSERT INTO accounts (username, password, role) VALUES ('gone', 'x', 'viewer')")
    old.execute("DELETE FROM accounts WHERE username = 'gone'")
    old.commit()
    old.close()
    for _ in range(2):  # the second start must change nothing
        app = create_app(settings, k20)
    admin, status = login(app, "admin", "the old password")
    assert status == 204
    assert add(admin, "olga", "operator").status_code == 201
    assert ids(admin) == {"admin": 1, "olga": 3}  # 2 was used by a deleted account
