import pytest

from application.use_cases.item_use_cases import ItemUseCases
from domain.entities.item import Item


class InMemoryItemRepository:
    """领域仓储接口的内存假件：应用/领域层单测无需数据库。"""

    def __init__(self) -> None:
        self._items: dict[int, Item] = {}
        self._next_id = 1

    def add(self, item: Item) -> Item:
        item.id = self._next_id
        self._next_id += 1
        self._items[item.id] = item
        return item

    def get(self, item_id: int) -> Item | None:
        return self._items.get(item_id)

    def list(self) -> list[Item]:
        return list(self._items.values())

    def update(self, item: Item) -> Item | None:
        if item.id not in self._items:
            return None
        self._items[item.id] = item
        return item

    def delete(self, item_id: int) -> bool:
        return self._items.pop(item_id, None) is not None


@pytest.fixture()
def use_cases() -> ItemUseCases:
    return ItemUseCases(InMemoryItemRepository())


def test_create_get_list(use_cases):
    item = use_cases.create(name="苹果", price_cents=300)
    assert item.id == 1
    assert use_cases.get(item.id) is item
    assert use_cases.get(9999) is None
    assert len(use_cases.list()) == 1


def test_update_and_delete(use_cases):
    item = use_cases.create(name="苹果", price_cents=300)
    updated = use_cases.update(item.id, price_cents=500)
    assert updated is not None
    assert updated.price_cents == 500
    assert updated.name == "苹果"
    assert use_cases.update(9999, name="梨") is None
    assert use_cases.delete(item.id) is True
    assert use_cases.delete(item.id) is False


def test_entity_invariants():
    with pytest.raises(ValueError):
        Item(name="")
    with pytest.raises(ValueError):
        Item(name="x", price_cents=-1)
