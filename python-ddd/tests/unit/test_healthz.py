from contextlib import contextmanager
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from interfaces.api.health import make_health_router
from shared.config import get_settings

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


def _app(engine) -> FastAPI:
    app = FastAPI()
    app.include_router(make_health_router(engine), prefix=f"/{PROJECT}")
    return app


def test_healthz_liveness() -> None:
    client = TestClient(_app(_ok_engine()))
    assert client.get(f"/{PROJECT}/healthz").status_code == 200


def test_readyz_ready() -> None:
    client = TestClient(_app(_ok_engine()))
    assert client.get(f"/{PROJECT}/readyz").status_code == 200


def test_readyz_db_down() -> None:
    client = TestClient(_app(_down_engine()))
    assert client.get(f"/{PROJECT}/readyz").status_code == 503
