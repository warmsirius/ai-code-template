# 门禁③最小端到端：真实 uvicorn 进程 + 真实 PG（APP_DATABASE_URL）。
# 前置：make db-up && make migrate；数据库不可用时按门禁语义失败（不 skip）。
#
# 与 tests/integration 的区别：integration 用进程内 TestClient + sqlite 假库；
# 这里启动真正的服务器子进程、走真实 HTTP + 真实数据库——门禁③要测的就是这条完整链路。

import socket
import subprocess
import sys
import time

import httpx
import pytest

from shared.config import get_settings

# 路由统一挂在 /{项目名} 前缀下（如 /my-service/healthz），先取出项目名用于拼 URL
PROJECT = get_settings().project_name


@pytest.fixture(scope="module")
def client():
    """起一个真实 uvicorn 子进程，等它就绪后把 HTTP 客户端交给测试用。

    scope="module"：整个文件只起一次服务、所有测试共用，而不是每个测试都重启一遍。
    """
    # 让操作系统随机分配一个空闲端口（bind 到端口 0 的含义）。
    # 不写死 8000：开发时 make dev 可能正占用着它
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    # 用当前虚拟环境的 Python（sys.executable）启动真实 uvicorn 服务器子进程，
    # 与 make dev 起的是同一个东西；输出丢弃，保持 pytest 输出干净
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "--app-dir", "src", "app.main:app",
         "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=5) as c:
            # 服务启动需要几秒，不能立刻发请求——轮询等待就绪（起子进程做测试的固定套路）
            deadline = time.monotonic() + 15
            while True:
                try:
                    if c.get(f"/{PROJECT}/healthz").status_code == 200:
                        yield c  # 就绪：把客户端交给测试；测试跑完后回到这里
                        return
                except httpx.TransportError:
                    pass  # 连不上 = 端口还没人监听，服务还没起来，等 0.2s 再试
                # poll() 非 None = 子进程已经死了，等也没用；超过 15s 仍不就绪同理：
                # 门禁如实变红，并把最常见的原因写在报错里
                if proc.poll() is not None or time.monotonic() > deadline:
                    pytest.fail("服务未就绪：先 make db-up && make migrate 再跑 e2e")
                time.sleep(0.2)
    finally:
        # 测试结束后收摊：杀掉子进程，不留孤儿服务占端口；
        # poll() 非 None 说明进程已自己退出，此时再发信号会报错，先判断一下
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)


def test_readyz_and_crud_roundtrip(client):
    # readyz 内部会真连 PG 执行 SELECT 1：返回 200 = 数据库可达 + 迁移已生效，
    # 这正是门禁③"部署后验证 /readyz"要确认的东西
    assert client.get(f"/{PROJECT}/readyz").status_code == 200

    # 一条最短业务生命线：创建 → 查询 → 删除 → 确认删掉
    r = client.post(
        f"/{PROJECT}/sample-items", json={"name": "e2e-smoke", "price_cents": 1}
    )
    assert r.status_code == 201
    url = f"/{PROJECT}/sample-items/{r.json()['id']}"
    assert client.get(url).json()["name"] == "e2e-smoke"
    # 冒烟数据即建即删，跑完数据库里不留任何测试残留
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
