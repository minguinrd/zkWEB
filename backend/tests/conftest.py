import pytest

from app.config import Settings
from app.db import connect_db
from app.device import K20
from app.fake_zk import FakeZK


@pytest.fixture
def settings(tmp_path):
    return Settings(
        admin_password="correct horse battery",
        session_secret="x" * 32,
        fake_device=True,
        db_path=str(tmp_path / "test.db"),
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
