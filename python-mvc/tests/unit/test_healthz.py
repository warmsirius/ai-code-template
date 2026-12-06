from contextlib import contextmanager
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import create_app
from core.config import get_settings

PROJECT = get_settings().project_name


def _ok_engine() -> SimpleNamespace:
    def connect():
        @contextmanager
        def _ctx():
            yield SimpleNamespace(execute=lambda stmt: None)

        return _ctx()

    return SimpleNamespace(connect=connect)


def _down_engine() -> SimpleNamespace:
    def connect():
        raise RuntimeError("db down")

    return SimpleNamespace(connect=connect)


def test_healthz_liveness() -> None:
    client = TestClient(create_app())
    assert client.get(f"/{PROJECT}/healthz").status_code == 200


def test_readyz_ready(monkeypatch) -> None:
    monkeypatch.setattr("core.healthz.engine", _ok_engine())
    client = TestClient(create_app())
    assert client.get(f"/{PROJECT}/readyz").status_code == 200


def test_readyz_db_down(monkeypatch) -> None:
    monkeypatch.setattr("core.healthz.engine", _down_engine())
    client = TestClient(create_app())
    assert client.get(f"/{PROJECT}/readyz").status_code == 503
