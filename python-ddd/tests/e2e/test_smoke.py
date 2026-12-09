# 门禁③最小端到端：真实 uvicorn 进程 + 真实 PG（APP_DATABASE_URL）。
# 前置：make db-up && make migrate；数据库不可用时按门禁语义失败（不 skip）。
import socket
import subprocess
import sys
import time

import httpx
import pytest

from shared.config import get_settings

PROJECT = get_settings().project_name


@pytest.fixture(scope="module")
def client():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "--app-dir", "src", "app.main:app",
         "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=5) as c:
            deadline = time.monotonic() + 15
            while True:
                try:
                    if c.get(f"/{PROJECT}/healthz").status_code == 200:
                        yield c
                        return
                except httpx.TransportError:
                    pass
                if proc.poll() is not None or time.monotonic() > deadline:
                    pytest.fail("服务未就绪：先 make db-up && make migrate 再跑 e2e")
                time.sleep(0.2)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)


def test_readyz_and_crud_roundtrip(client):
    # 就绪探针走真实数据库（部署后门禁③用它确认迁移生效）
    assert client.get(f"/{PROJECT}/readyz").status_code == 200

    r = client.post(
        f"/{PROJECT}/sample-items", json={"name": "e2e-smoke", "price_cents": 1}
    )
    assert r.status_code == 201
    url = f"/{PROJECT}/sample-items/{r.json()['id']}"
    assert client.get(url).json()["name"] == "e2e-smoke"
    # 冒烟数据即建即删，对环境零残留
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
