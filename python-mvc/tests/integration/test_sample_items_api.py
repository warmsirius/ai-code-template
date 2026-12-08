import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import create_app
from core.config import get_settings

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
