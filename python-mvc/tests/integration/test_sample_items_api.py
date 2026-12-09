import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import create_app
from core.config import Settings, get_settings

PROJECT = get_settings().project_name


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    from models.base import Base

    Base.metadata.create_all(engine)
    monkeypatch.setattr(
        "core.db.SessionLocal", sessionmaker(bind=engine, expire_on_commit=False)
    )
    # debug=False（生产语义）：debug 模式下框架对 500 返回调试页而非统一结构
    monkeypatch.setattr("app.main.get_settings", lambda: Settings(debug=False))
    # raise_server_exceptions=False：让 500 走全局处理器返回统一错误结构
    return TestClient(create_app(), raise_server_exceptions=False)


def test_sample_items_crud_roundtrip(client):
    payload = {"name": "苹果", "price_cents": 300}
    r = client.post(f"/{PROJECT}/sample-items", json=payload)
    assert r.status_code == 201
    item = r.json()
    assert item["name"] == "苹果"
    assert item["price_cents"] == 300

    url = f"/{PROJECT}/sample-items/{item['id']}"

    assert client.get(url).status_code == 200

    r = client.patch(url, json={"price_cents": 500})
    assert r.json()["price_cents"] == 500
    assert r.json()["name"] == "苹果"

    assert len(client.get(f"/{PROJECT}/sample-items").json()) == 1

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    r = client.patch(url, json={"name": "梨"})
    assert r.status_code == 404

def test_http_404_uses_uniform_shape(client):
    r = client.get(f"/{PROJECT}/sample-items/999999")
    assert r.status_code == 404
    body = r.json()
    assert body["code"] == "not_found"
    assert body["message"] == "item not found"
    assert body["detail"] is None


def test_sample_items_validation(client):
    r = client.post(f"/{PROJECT}/sample-items", json={"name": ""})
    assert r.status_code == 422
    body = r.json()
    assert body["code"] == "validation_error"
    assert body["message"] == "invalid request"
    assert body["detail"]
    r = client.post(f"/{PROJECT}/sample-items", json={"name": "x", "price_cents": -1})
    assert r.status_code == 422


def test_app_error_maps_to_uniform_response(client, monkeypatch):
    from core.errors import AppError
    from services import sample_item_service as svc

    def boom(db, data):
        raise AppError("演示业务错误", code="demo_error")

    monkeypatch.setattr(svc, "create_item", boom)
    r = client.post(f"/{PROJECT}/sample-items", json={"name": "x"})
    assert r.status_code == 400
    assert r.json() == {
        "code": "demo_error",
        "message": "演示业务错误",
        "detail": None,
    }


def test_unhandled_error_maps_to_500(client, monkeypatch):
    from services import sample_item_service as svc

    def boom(db, data):
        raise RuntimeError("boom")

    monkeypatch.setattr(svc, "create_item", boom)
    r = client.post(f"/{PROJECT}/sample-items", json={"name": "x"})
    assert r.status_code == 500
    assert r.json() == {
        "code": "internal_error",
        "message": "internal server error",
        "detail": None,
    }


def test_request_logging_adds_request_id(client, caplog):
    with caplog.at_level(logging.INFO, logger="app.request"):
        r = client.get(f"/{PROJECT}/sample-items")
    req_id = r.headers["X-Request-ID"]
    assert len(req_id) == 12
    assert "status=200" in caplog.text
    # req_id 已贯穿到该请求的所有日志记录
    assert any(getattr(rec, "req_id", None) == req_id for rec in caplog.records)


def test_cors_allows_local_frontend(client):
    headers = {"Origin": "http://localhost:3000"}
    r = client.options(
        f"/{PROJECT}/sample-items",
        headers={**headers, "Access-Control-Request-Method": "POST"},
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    r = client.get(f"/{PROJECT}/sample-items", headers=headers)
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_rejects_unknown_origin(client):
    r = client.options(
        f"/{PROJECT}/sample-items",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert r.status_code == 400
    assert "access-control-allow-origin" not in r.headers
