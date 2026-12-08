from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.entities.item import Item
from domain.repositories.item_repository import ItemRepository
from infrastructure.persistence.item_model import ItemModel


class SqlAlchemyItemRepository(ItemRepository):
    """仓储实现：Session 由组合根按请求注入；只 flush，提交由请求事务统一执行。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, item: Item) -> Item:
        row = ItemModel(name=item.name, price_cents=item.price_cents)
        self.db.add(row)
        self.db.flush()
        self.db.refresh(row)
        return self._to_entity(row)

    def get(self, item_id: int) -> Item | None:
        row = self.db.get(ItemModel, item_id)
        return self._to_entity(row) if row else None

    def list(self) -> list[Item]:
        rows = self.db.scalars(select(ItemModel).order_by(ItemModel.id))
        return [self._to_entity(row) for row in rows]

    def update(self, item: Item) -> Item | None:
        row = self.db.get(ItemModel, item.id)
        if row is None:
            return None
        row.name = item.name
        row.price_cents = item.price_cents
        self.db.flush()
        self.db.refresh(row)
        return self._to_entity(row)

    def delete(self, item_id: int) -> bool:
        row = self.db.get(ItemModel, item_id)
        if row is None:
            return False
        self.db.delete(row)
        self.db.flush()
        return True

    @staticmethod
    def _to_entity(row: ItemModel) -> Item:
        """实体 ↔ ORM 映射；聚合根变复杂时在此拆装关联对象。"""
        return Item(
            id=row.id,
            name=row.name,
            price_cents=row.price_cents,
            created_at=row.created_at,
        )
