from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.persistence.base import Base


class SampleItemModel(Base):
    """持久化模型（sample 前缀标识，可整组删除）：与领域实体 SampleItem 一一映射。"""

    __tablename__ = "sample_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    price_cents: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
