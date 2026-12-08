from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.entities.sample_item import SampleItem
from domain.repositories.sample_item_repository import SampleItemRepository
from infrastructure.persistence.sample_item_model import SampleItemModel


class SqlAlchemySampleItemRepository(SampleItemRepository):
    """仓储实现（sample 前缀标识，可整组删除）：Session 由组合根按请求注入。

    只 flush，提交由请求事务（get_db）统一执行。
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, item: SampleItem) -> SampleItem:
        row = SampleItemModel(name=item.name, price_cents=item.price_cents)
        self.db.add(row)
        self.db.flush()
        self.db.refresh(row)
        return self._to_entity(row)

    def get(self, item_id: int) -> SampleItem | None:
        row = self.db.get(SampleItemModel, item_id)
        return self._to_entity(row) if row else None

    def list(self) -> list[SampleItem]:
        rows = self.db.scalars(select(SampleItemModel).order_by(SampleItemModel.id))
        return [self._to_entity(row) for row in rows]

    def update(self, item: SampleItem) -> SampleItem | None:
        row = self.db.get(SampleItemModel, item.id)
        if row is None:
            return None
        row.name = item.name
        row.price_cents = item.price_cents
        self.db.flush()
        self.db.refresh(row)
        return self._to_entity(row)

    def delete(self, item_id: int) -> bool:
        row = self.db.get(SampleItemModel, item_id)
        if row is None:
            return False
        self.db.delete(row)
        self.db.flush()
        return True

    @staticmethod
    def _to_entity(row: SampleItemModel) -> SampleItem:
        """实体 ↔ ORM 映射；聚合根变复杂时在此拆装关联对象。"""
        return SampleItem(
            id=row.id,
            name=row.name,
            price_cents=row.price_cents,
            created_at=row.created_at,
        )
