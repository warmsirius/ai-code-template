import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from infrastructure.persistence.base import Base
from shared.config import Settings, get_settings

PROJECT = get_settings().project_name


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_url = f"sqlite:///{tmp_path}/it.db"
    # 组合根从 get_settings 取连接串；替换后 create_app 全部装配落在 sqlite 上
    monkeypatch.setattr("app.main.get_settings", lambda: Settings(database_url=db_url))
    engine = create_engine(db_url)
    Base.metadata.create_all(engine)
    engine.dispose()
    from app.main import create_app

    return TestClient(create_app())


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


def test_sample_items_validation(client):
    assert client.post(f"/{PROJECT}/sample-items", json={"name": ""}).status_code == 422
    r = client.post(f"/{PROJECT}/sample-items", json={"name": "x", "price_cents": -1})
    assert r.status_code == 422
