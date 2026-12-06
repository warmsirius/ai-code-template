"""Alembic 环境：连接串取 APP_DATABASE_URL，元数据接入点见 TODO。"""

import os

from alembic import context
from sqlalchemy import engine_from_config

config = context.config
if app_db_url := os.environ.get("APP_DATABASE_URL"):
    config.set_main_option("sqlalchemy.url", app_db_url)

# TODO: 引入持久化模型元数据后替换 None（DDD：src/infrastructure/persistence）
#   from infrastructure.persistence.base import Base
#   target_metadata = Base.metadata
target_metadata = None


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
