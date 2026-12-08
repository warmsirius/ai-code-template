"""示例服务（sample 前缀标识，可整组删除）。
业务规则与持久化编排在此；HTTP 语义留给控制器。
提交统一由 core.db.get_db 在请求结束时执行（请求即事务），这里只 flush。
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.sample_item import SampleItem
from schemas.sample_item import SampleItemCreate, SampleItemUpdate


def create_item(db: Session, data: SampleItemCreate) -> SampleItem:
    item = SampleItem(name=data.name, price_cents=data.price_cents)
    db.add(item)
    db.flush()
    db.refresh(item)
    return item


def list_items(db: Session) -> list[SampleItem]:
    return list(db.scalars(select(SampleItem).order_by(SampleItem.id)))


def get_item(db: Session, item_id: int) -> SampleItem | None:
    return db.get(SampleItem, item_id)


def update_item(db: Session, item_id: int, data: SampleItemUpdate) -> SampleItem | None:
    item = db.get(SampleItem, item_id)
    if item is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(item, field, value)
    db.flush()
    db.refresh(item)
    return item


def delete_item(db: Session, item_id: int) -> bool:
    item = db.get(SampleItem, item_id)
    if item is None:
        return False
    db.delete(item)
    db.flush()
    return True
