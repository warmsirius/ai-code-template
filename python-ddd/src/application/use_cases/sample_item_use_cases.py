from dataclasses import dataclass

from domain.entities.item import Item
from domain.repositories.item_repository import ItemRepository


@dataclass
class ItemUseCases:
    """应用层示例（可删）：业务动作只依赖仓储接口；规模变大可按动作拆独立用例类。"""

    repository: ItemRepository

    def create(self, name: str, price_cents: int = 0) -> Item:
        return self.repository.add(Item(name=name, price_cents=price_cents))

    def get(self, item_id: int) -> Item | None:
        return self.repository.get(item_id)

    def list(self) -> list[Item]:
        return self.repository.list()

    def update(
        self, item_id: int, *, name: str | None = None, price_cents: int | None = None
    ) -> Item | None:
        item = self.repository.get(item_id)
        if item is None:
            return None
        item.update(name=name, price_cents=price_cents)
        return self.repository.update(item)

    def delete(self, item_id: int) -> bool:
        return self.repository.delete(item_id)
