# 开发指南（MVC）

新项目第一天读这一份就够：如何起环境、如何新增一个业务功能、约定在哪。

## 起环境（5 分钟）

    cp .env.example .env
    uv sync
    make db-up      # 一键起本地 PostgreSQL（compose.yaml；本机已装 PG 则改 .env 连接串）
    make migrate    # dev/test 线迁移（migrations/dev）建表
    make dev        # API 文档 http://127.0.0.1:8000/docs

## 分层职责（请求 → 控制器 → 业务 → 模型）

    src/app/main.py      应用工厂：中间件/路由/错误处理挂载
    src/controllers/     路由与 HTTP 语义（参数校验、状态码映射），聚合点 controllers/__init__.py
    src/services/        业务规则与持久化编排（只 flush，提交由请求事务统一执行）
    src/models/          ORM 模型，Base 在 models/base.py
    src/schemas/         pydantic 请求/响应模型
    src/core/            配置 / 数据库会话 / 日志 / 错误 / 请求日志

## 新增一个业务功能（五步走）

以内置 sample-items 切片为参照（全链 sample 前缀，可整组删除）：

1. **建模型**：照 `models/sample_item.py` 写表模型
2. **改表结构走 dev/test 线迁移**（保数据 ALTER，测试数据不丢）：

       make migration m="add remark to orders"   # 生成（migrations/dev/）
       make migrate                              # 应用

   功能完成、准备进发布线时，把同样的变更生成到发布线并核对：

       APP_DATABASE_URL=<staging 同构库> make migration-prod m="add remark to orders"
       make db-diff                              # 双线库结构必须一致（差异即失败）

   发布流程：部署 staging → `make migrate-prod`（发布人显式执行）→ prod 应用
   同一 commit 的文件（详见 promotion.md 数据库版本线）。

3. **写业务**：schema → service → controller，再把 controller 挂进
   `controllers/__init__.py`
4. **过门禁①**：`make lint && make test && make build`
5. **测试放置**：纯逻辑放 `tests/unit`；接口级放 `tests/integration`
   （参照 `test_sample_items_api.py`，sqlite 全链路，不依赖真实 PG）

## 新建文件清单（以 Order 业务为例）

最省事的路径：每个新文件直接复制对应的 sample 文件改名，替换 Item → Order。

    src/models/order.py               # Order(Base) 表模型
    src/schemas/order.py              # OrderCreate / OrderUpdate / OrderRead
    src/services/order_service.py     # create_order / get_order / ...
    src/controllers/order.py          # router = APIRouter(prefix="/orders")
    tests/unit/test_order_service.py
    tests/integration/test_order_api.py

挂点两处：`controllers/__init__.py` include 路由；
`models/__init__.py` 导出 Order（alembic 靠包聚合 import 发现新表）。

命名约定：文件与类用单数（`order.py` / `Order`）；路由前缀与表名用复数
（`/orders`、`orders`）；迁移描述动词开头（`"create orders"`）。

## 删除示例

最好在写第一个功能之前删；若已产生自己的后续迁移，保留 `0001` 迁移文件、
只删代码即可（闲置表无害）。删除前清掉示例表：本地 `make migrate-rollback`（dev/test 线）；
staging 已执行过发布线迁移则 `make migrate-prod-rollback`。

删除这六个文件：`src/controllers/sample.py`、`src/services/sample_item_service.py`、
`src/models/sample_item.py`、`src/schemas/sample_item.py`、
`tests/unit/test_sample_item_service.py`、`tests/integration/test_sample_items_api.py`，
并去掉 `controllers/__init__.py` 的 include 行、`models/__init__.py` 的导出行。
删完用 `grep -ri sample src/ tests/` 确认无残留（迁移目录除外）。

## 日常约定

- **错误**：业务校验失败抛 `AppError`（`core/errors.py`），子类覆写
  `status_code` / `code` 表达语义；处理器统一转 `{"code", "msg", "data"}`。
  业务代码不要直接用 HTTPException
- **日志**：`logging.getLogger(__name__)` 即可，自动带 req_id 落
  `logs/yyyy-mm-dd.log`（保留 14 天）；排查单个请求拿响应头 `X-Request-ID`
  在日志里 grep `[req_id]`
- **配置与密钥**：优先级 真实环境变量 > `.env` > `config/{APP_ENV}.yaml` > 默认值；
  密钥永不入仓，yaml 只放非密项
- **金额**：一律整数分存储，避免浮点误差
- **跨域**：dev 默认放开本地前端（3000/5173），生产来源由
  `APP_CORS_ORIGINS`（JSON 数组）注入

## 门禁与测试速查

    make lint            # ruff + mypy，合并主干前必绿
    make test            # 单测 + 覆盖率 ≥80%
    make migration-check # 模型↔迁移一致性（门禁①；前置 make db-up，防忘生成迁移）
    make integration     # 集成测试：sqlite 回归 + 真 PG 迁移链路（前置 make db-up）
    make e2e             # 端到端：真实服务 + 真实 PG（先 make db-up && make migrate）
    make audit           # 依赖漏洞扫描（需联网）

层级流转规则见 `promotion.md`；上线检查单见 `release-checklist.md`。
