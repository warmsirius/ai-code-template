# 门禁②真实集成：一次性 PG 库走 alembic 迁移建表（非 create_all）+ 业务 CRUD。
# 迁移脚本本身的问题（SQL 错/漏表）在这里就会红，sqlite 回归测不到。
# 前置：make db-up；数据库不可用按门禁语义失败（不 skip）。

import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.main import create_app
from core.config import Settings, get_settings

PROJECT = get_settings().project_name


@pytest.fixture()
def client(monkeypatch):
    # 连接串沿用 .env 的 APP_DATABASE_URL，只把库名换成一次性的 app_it_<pid>：
    # 不碰开发者正在用的 dev 库，跑完即删
    url = make_url(get_settings().database_url)
    scratch = f"app_it_{os.getpid()}"
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as c:
            c.execute(text(f'CREATE DATABASE "{scratch}"'))
    except Exception:
        pytest.fail("数据库不可达：先 make db-up 再跑 integration")
    try:
        # str(URL) 会把密码渲染成 ***（防泄漏），拿它连接必然认证失败；
        # 取真实连接串必须用 render_as_string(hide_password=False)
        scratch_url = url.set(database=scratch).render_as_string(hide_password=False)
        # 用与 make migrate 完全相同的命令建表——测的就是迁移线本身
        r = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            env={**os.environ, "APP_DATABASE_URL": scratch_url},
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0, r.stdout + r.stderr

        engine = create_engine(scratch_url)
        monkeypatch.setattr(
            "core.db.SessionLocal", sessionmaker(bind=engine, expire_on_commit=False)
        )
        # debug=False（生产语义）：debug 模式下框架对 500 返回调试页而非统一结构
        monkeypatch.setattr("app.main.get_settings", lambda: Settings(debug=False))
        yield TestClient(create_app(), raise_server_exceptions=False)
        engine.dispose()
    finally:
        with admin.connect() as c:
            # WITH (FORCE) 先踢掉残留连接再删库（PG13+）
            c.execute(text(f'DROP DATABASE "{scratch}" WITH (FORCE)'))


def test_crud_on_alembic_migrated_schema(client):
    # 库是从零新建的、全程没有 create_all：CRUD 能走通 = 表结构完全由迁移线生成
    r = client.post(
        f"/{PROJECT}/sample-items", json={"name": "pg-it", "price_cents": 1}
    )
    assert r.status_code == 201
    url = f"/{PROJECT}/sample-items/{r.json()['id']}"
    assert client.get(url).json()["name"] == "pg-it"
    assert client.patch(url, json={"price_cents": 2}).json()["price_cents"] == 2
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
