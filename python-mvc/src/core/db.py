from sqlalchemy import create_engine

from core.config import get_settings

# shortcut: 模块级单例足够模板使用，连接池调优待真实负载后再做
engine = create_engine(get_settings().database_url, pool_pre_ping=True)
