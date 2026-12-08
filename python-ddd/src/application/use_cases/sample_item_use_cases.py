from dataclasses import dataclass

from domain.entities.sample_item import SampleItem
from domain.repositories.sample_item_repository import SampleItemRepository


@dataclass
class SampleItemUseCases:
    """示例用例（sample 前缀标识，可整组删除）：业务动作只依赖仓储接口。

    规模变大可按动作拆成独立用例类。
    """

    repository: SampleItemRepository

    def create(self, name: str, price_cents: int = 0) -> SampleItem:
        return self.repository.add(SampleItem(name=name, price_cents=price_cents))

    def get(self, item_id: int) -> SampleItem | None:
        return self.repository.get(item_id)

    def list(self) -> list[SampleItem]:
        return self.repository.list()

    def update(
        self, item_id: int, *, name: str | None = None, price_cents: int | None = None
    ) -> SampleItem | None:
        item = self.repository.get(item_id)
        if item is None:
            return None
        item.update(name=name, price_cents=price_cents)
        return self.repository.update(item)

    def delete(self, item_id: int) -> bool:
        return self.repository.delete(item_id)
