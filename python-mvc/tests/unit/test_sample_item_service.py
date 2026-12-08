import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.base import Base
from schemas.sample_item import SampleItemCreate, SampleItemUpdate
from services import sample_item_service


@pytest.fixture()
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        yield session


def test_create_and_get(db):
    data = SampleItemCreate(name="苹果", price_cents=300)
    item = sample_item_service.create_item(db, data)
    assert item.id is not None
    assert item.created_at is not None
    assert sample_item_service.get_item(db, item.id) is not None
    assert sample_item_service.get_item(db, 9999) is None


def test_update_partial(db):
    data = SampleItemCreate(name="苹果", price_cents=300)
    item = sample_item_service.create_item(db, data)
    data = SampleItemUpdate(price_cents=500)
    updated = sample_item_service.update_item(db, item.id, data)
    assert updated is not None
    assert updated.price_cents == 500
    assert updated.name == "苹果"
    missing = sample_item_service.update_item(db, 9999, SampleItemUpdate(name="梨"))
    assert missing is None

def test_list_and_delete(db):
    sample_item_service.create_item(db, SampleItemCreate(name="a"))
    sample_item_service.create_item(db, SampleItemCreate(name="b"))
    items = sample_item_service.list_items(db)
    assert len(items) == 2
    first = items[0].id
    assert sample_item_service.delete_item(db, first) is True
    assert sample_item_service.delete_item(db, first) is False
    assert len(sample_item_service.list_items(db)) == 1
