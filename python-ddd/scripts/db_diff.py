"""比较两个数据库的表结构差异（make db-diff）。

A = APP_DATABASE_URL（dev/test 线库），B = APP_STAGING_DATABASE_URL（staging 库）。
URL 取值与运行时同规：真实环境变量 > .env。逐表逐列比对类型与可空，
有差异时逐条打印并返回退出码 1（可作发布线门禁）；一致返回 0。
"""

import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect


def _url(var: str) -> str:
    url = os.environ.get(var)
    if url:
        return url
    env_file = Path(".env")
    if env_file.is_file():
        for line in env_file.read_text().splitlines():
            if line.startswith(f"{var}="):
                return line.partition("=")[2].strip()
    sys.exit(f"缺少 {var}：请设置环境变量或在 .env 中配置")


def _mask(url: str) -> str:
    """日志里不打印凭据，只显示 host/db。"""
    return url.rpartition("@")[2] if "@" in url else url


def _schema(url: str) -> dict[str, dict[str, str]]:
    """表名 -> {列名: "类型 nullable"}；只看 public，跳过 alembic_version。"""
    insp = inspect(create_engine(url))
    tables = {}
    for table in sorted(insp.get_table_names(schema="public")):
        if table == "alembic_version":
            continue
        tables[table] = {
            col["name"]: f"{col['type']} nullable={col['nullable']}"
            for col in insp.get_columns(table, schema="public")
        }
    return tables


def main() -> int:
    url_a, url_b = _url("APP_DATABASE_URL"), _url("APP_STAGING_DATABASE_URL")
    print(f"A (dev/test 线): {_mask(url_a)}")
    print(f"B (staging 线):  {_mask(url_b)}")
    a, b = _schema(url_a), _schema(url_b)
    diffs: list[str] = []
    for name in sorted(set(a) | set(b)):
        if name not in a:
            diffs.append(f"仅 B 有表 {name}")
            continue
        if name not in b:
            diffs.append(f"仅 A 有表 {name}")
            continue
        for col in sorted(set(a[name]) | set(b[name])):
            ca, cb = a[name].get(col), b[name].get(col)
            if ca != cb:
                diffs.append(f"表 {name}.{col}: A=[{ca}] / B=[{cb}]")
    if diffs:
        print(f"两线结构存在差异（{len(diffs)} 处）：")
        for d in diffs:
            print(f"  - {d}")
        return 1
    print(f"两线结构一致（{len(a)} 张业务表）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
