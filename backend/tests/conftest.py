import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.session import init_db, reset_session_state


@pytest.fixture()
def app_env(tmp_path, monkeypatch):
    data_root = tmp_path / "data"
    data_root.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("DATA_ROOT", str(data_root))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(data_root / 'app.db').as_posix()}")
    monkeypatch.setenv("OMNIVOICE_DEVICE", "cpu")

    get_settings.cache_clear()
    reset_session_state()
    init_db()

    yield {"data_root": data_root}

    get_settings.cache_clear()
    reset_session_state()


@pytest.fixture()
def client(app_env):
    from app.main import create_app

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
