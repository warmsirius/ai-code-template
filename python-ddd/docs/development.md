# 开发指南（DDD）

新项目第一天读这一份就够：如何起环境、如何新增一个业务功能、约定在哪。

## 起环境（5 分钟）

    cp .env.example .env
    uv sync
    make db-up      # 一键起本地 PostgreSQL（compose.yaml；本机已装 PG 则改 .env 连接串）
    make migrate    # dev/test 线迁移（migrations/dev）建表
    make dev        # API 文档 http://127.0.0.1:8000/docs

## 分层职责（依赖单向向内：interfaces → application → domain）

    src/app/main.py             组合根：唯一装配点，基础设施实例只在此被引用
    src/interfaces/             路由工厂 + pydantic schema（HTTP 语义）
    src/application/           用例（业务动作编排，只依赖仓储接口）
    src/domain/                实体（不变式） + 仓储接口（零框架依赖）
    src/infrastructure/        ORM 模型 + 仓储实现（实体 ↔ ORM 映射）
    src/shared/                配置 / 日志 / 错误基类

## 新增一个业务功能（五步走）

以内置 sample-items 切片为参照（全链 sample 前缀，可整组删除）：

1. **建模型**：照 `infrastructure/persistence/sample_item_model.py` 写表模型
2. **改表结构走 dev/test 线迁移**（保数据 ALTER，测试数据不丢）：

       make migration m="add remark to orders"   # 生成（migrations/dev/）
       make migrate                              # 应用

   功能完成、准备进发布线时，把同样的变更生成到发布线并核对：

       APP_DATABASE_URL=<staging 同构库> make migration-prod m="add remark to orders"
       make db-diff                              # 双线库结构必须一致（差异即失败）

   发布流程：部署 staging → `make migrate-prod`（发布人显式执行）→ prod 应用
   同一 commit 的文件（详见 promotion.md 数据库版本线）。

3. **写业务**：domain 实体 → repository 接口 → use case → ORM/仓储实现 →
   interfaces 路由工厂 → 组合根 `main.py` 装配
4. **过门禁①**：`make lint && make test && make build`
5. **测试放置**：纯逻辑放 `tests/unit`（参照 `test_sample_item_use_cases.py`，
   用内存假仓储可完全免库）；接口级放 `tests/integration`
   （参照 `test_sample_items_api.py`，sqlite 全链路，不依赖真实 PG）

## 新建文件清单（以 Order 业务为例）

最省事的路径：每个新文件直接复制对应的 sample 文件改名，替换 SampleItem → Order。

    src/domain/entities/order.py                  # Order 实体 + 不变式
    src/domain/repositories/order_repository.py  # OrderRepository(Protocol)
    src/application/use_cases/order_use_cases.py # OrderUseCases
    src/infrastructure/persistence/order_model.py      # OrderModel(Base)
    src/infrastructure/persistence/order_repository.py # SqlAlchemyOrderRepository
    src/interfaces/schemas/order.py              # pydantic schema
    src/interfaces/api/order.py                  # make_order_router(...)
    tests/unit/test_order_use_cases.py           # 内存假仓储，免库
    tests/integration/test_order_api.py

挂点三处：`persistence/__init__.py` 导出 OrderModel（alembic 靠包聚合 import
发现新表）；组合根 `main.py` 里照 `get_sample_item_use_cases` 加
`get_order_use_cases` 依赖函数，并
`app.include_router(make_order_router(get_order_use_cases), prefix=...)`。

命名约定：文件与类用单数（`order.py` / `Order`）；路由前缀与表名用复数
（`/orders`、`orders`）；迁移描述动词开头（`"create orders"`）。

## 删除示例

最好在写第一个功能之前删；若已产生自己的后续迁移，保留 `0001` 迁移文件、
只删代码即可（闲置表无害）。删除前清掉示例表：本地 `make migrate-rollback`（dev/test 线）；
staging 已执行过发布线迁移则 `make migrate-prod-rollback`。

删除这九个文件：`src/domain/entities/sample_item.py`、
`src/domain/repositories/sample_item_repository.py`、
`src/application/use_cases/sample_item_use_cases.py`、
`src/infrastructure/persistence/sample_item_model.py`、
`src/infrastructure/persistence/sample_item_repository.py`、
`src/interfaces/schemas/sample_item.py`、`src/interfaces/api/sample_item.py`、
`tests/unit/test_sample_item_use_cases.py`、`tests/integration/test_sample_items_api.py`，
并去掉 `persistence/__init__.py` 的导出行、`main.py` 里的装配两行
（`get_sample_item_use_cases` 与 `include_router`）。
删完用 `grep -ri sample src/ tests/` 确认无残留（迁移目录除外）。

## 日常约定

- **错误**：业务校验失败抛 `AppError`（`shared/errors.py`，零框架依赖），子类覆写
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
