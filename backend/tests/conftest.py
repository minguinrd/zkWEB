import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import connect_db
from app.device import K20
from app.fake_zk import FakeZK
from app.main import create_app


@pytest.fixture(autouse=True)
def fast_hashing(monkeypatch):
    monkeypatch.setattr("app.accounts.SCRYPT_N", 2)


@pytest.fixture
def settings(tmp_path):
    return Settings(
        admin_password="correct horse battery",
        session_secret="x" * 32,
        fake_device=True,
        db_path=str(tmp_path / "test.db"),
        backup_path=str(tmp_path / "backups"),
    )


@pytest.fixture
def fake():
    return FakeZK()


@pytest.fixture
def k20(fake):
    return K20(lambda: fake)


@pytest.fixture
def db(settings):
    conn = connect_db(settings.db_path)
    yield conn
    conn.close()


@pytest.fixture
def anon(settings, k20):
    return TestClient(create_app(settings, k20))


@pytest.fixture
def client(anon, settings):
    response = anon.post(
        "/api/login", json={"username": "admin", "password": settings.admin_password}
    )
    assert response.status_code == 204
    return anon
