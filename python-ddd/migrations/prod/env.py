"""Alembic 环境：连接串沿用应用配置（环境变量 > .env > yaml > 默认值）。"""


from alembic import context
from sqlalchemy import engine_from_config

# 导入 persistence 包完成全部 ORM 模型注册；新增模型后确认可被此 import 触达
from infrastructure.persistence import Base
from shared.config import get_settings

config = context.config
# 连接串与运行时同一优先级链：真实环境变量 > .env > yaml > 默认值（%% 转义 % 字符）
config.set_main_option(
    "sqlalchemy.url", get_settings().database_url.replace("%", "%%")
)

target_metadata = Base.metadata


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
