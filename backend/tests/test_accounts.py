import pytest
from fastapi.testclient import TestClient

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


def test_every_route_has_the_right_access(client, viewer, anon):
    spec = client.get("/openapi.json").json()["paths"]
    routes = {(m.upper(), path) for path, methods in spec.items() for m in methods}
    assert VIEWER_MAY | PUBLIC < routes
    stranger = TestClient(client.app)
    for method, path in routes - PUBLIC:
        url = path.format(user_id="1", account_id="1", day="2026-01-05", report="daily", ext="csv")
        assert stranger.request(method, url).status_code == 401, (method, path)
        denied = viewer.request(method, url).status_code == 403
        assert denied == ((method, path) not in VIEWER_MAY), (method, path)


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
