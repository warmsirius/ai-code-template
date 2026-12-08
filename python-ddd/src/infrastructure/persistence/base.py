from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# 命名约定：约束名由 metadata 统一生成，迁移可复现、跨库稳定
naming_convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(referred_table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """ORM 基类：持久化模型继承此处；migrations/env.py 从 persistence 包取 metadata。"""

    metadata = MetaData(naming_convention=naming_convention)
