# 开发指南

新项目第一天读这一份就够：如何起环境、如何新增一个业务功能、约定在哪。

## 起环境（5 分钟）

    cp .env.example .env
    uv sync
    make db-up      # 一键起本地 PostgreSQL（compose.yaml；本机已装 PG 则改 .env 连接串）
    make migrate
    make dev        # API 文档 http://127.0.0.1:8000/docs

## 分层职责

**MVC**（请求 → 控制器 → 业务 → 模型）：

    src/app/main.py      应用工厂：中间件/路由/错误处理挂载
    src/controllers/     路由与 HTTP 语义（参数校验、状态码映射），聚合点 controllers/__init__.py
    src/services/        业务规则与持久化编排（只 flush，提交由请求事务统一执行）
    src/models/          ORM 模型，Base 在 models/base.py
    src/schemas/         pydantic 请求/响应模型
    src/core/            配置 / 数据库会话 / 日志 / 错误 / 请求日志

**DDD**（依赖单向向内：interfaces → application → domain；基础设施只在组合根被引用）：

    src/app/main.py             组合根：唯一装配点
    src/interfaces/             路由工厂 + pydantic schema（HTTP 语义）
    src/application/            用例（业务动作编排，只依赖仓储接口）
    src/domain/                 实体（不变式） + 仓储接口（零框架依赖）
    src/infrastructure/         ORM 模型 + 仓储实现（实体 ↔ ORM 映射）
    src/shared/                 配置 / 日志 / 错误基类

## 新增一个业务功能（五步走）

以内置 sample-items 切片为参照（全链 sample 前缀，可整组删除）：

1. **建模型**：照 `models/sample_item.py`（MVC）或
   `infrastructure/persistence/sample_item_model.py`（DDD）写表模型
2. **生成迁移并执行**（连接串与运行时同一条优先级链，`.env` 直接生效）：

       uv run alembic revision --autogenerate -m "create orders"
       make migrate

3. **写业务**：
   - MVC：schema → service → controller，再把 controller 挂进 `controllers/__init__.py`
   - DDD：domain 实体 → repository 接口 → use case → ORM/仓储实现 →
     interfaces 路由工厂 → 组合根 `main.py` 装配
4. **过门禁①**：`make lint && make test && make build`
5. **测试放置**：纯逻辑放 `tests/unit`（DDD 参照 `test_sample_item_use_cases.py`，
   用内存假仓储可完全免库）；接口级放 `tests/integration`
   （参照 `test_sample_items_api.py`，sqlite 全链路，不依赖真实 PG）

## 新建文件清单（以 Order 业务为例）

最省事的路径：每个新文件直接复制对应的 sample 文件改名，替换 Item → Order。
两模板各自要新建的文件与挂点如下。

MVC（4 个源文件 + 2 个测试）：

    src/models/order.py               # Order(Base) 表模型
    src/schemas/order.py              # OrderCreate / OrderUpdate / OrderRead
    src/services/order_service.py     # create_order / get_order / ...
    src/controllers/order.py          # router = APIRouter(prefix="/orders")
    tests/unit/test_order_service.py
    tests/integration/test_order_api.py

挂点两处：`controllers/__init__.py` include 路由；
`models/__init__.py` 导出 Order（alembic 靠包聚合 import 发现新表）。

DDD（7 个源文件 + 2 个测试）：

    src/domain/entities/order.py                  # Order 实体 + 不变式
    src/domain/repositories/order_repository.py  # OrderRepository(Protocol)
    src/application/use_cases/order_use_cases.py # OrderUseCases
    src/infrastructure/persistence/order_model.py      # OrderModel(Base)
    src/infrastructure/persistence/order_repository.py # SqlAlchemyOrderRepository
    src/interfaces/schemas/order.py              # pydantic schema
    src/interfaces/api/order.py                  # make_order_router(...)
    tests/unit/test_order_use_cases.py           # 用内存假仓储，免库
    tests/integration/test_order_api.py

挂点三处：`persistence/__init__.py` 导出 OrderModel（迁移注册用）；
组合根 `main.py` 里照 `get_sample_item_use_cases` 加依赖函数，
并 `app.include_router(make_order_router(get_order_use_cases), prefix=...)`。

命名约定：文件与类用单数（`order.py` / `Order`）；路由前缀与表名用复数
（`/orders`、`orders`）；迁移描述动词开头（`"create orders"`）。

## 删除示例

最好在写第一个功能之前删；若已产生自己的后续迁移，保留 `0001` 迁移文件、
只删代码即可（闲置表无害）。删除前回滚示例表：

    make migrate-rollback

然后删除全部 `sample` 前缀的源文件与测试（`ls src/**/sample*` 可全部列出），
并同步清理两处引用：MVC 的 `controllers/__init__.py` include 行；
DDD 的 `main.py` 路由工厂装配行、`models/persistence` 各自 `__init__.py` 的导出行。
删完用 `grep -ri sample src/ tests/` 确认无残留（迁移目录除外）。

## 日常约定

- **错误**：业务校验失败抛 `AppError`（MVC 在 `core/errors.py`，DDD 在
  `shared/errors.py`，零框架依赖），子类覆写 `status_code` / `code` 表达语义；
  处理器统一转 `{"code", "message", "detail"}`。业务代码不要直接用 HTTPException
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
    make integration     # 集成测试（sqlite，不需要真实 PG）
    make e2e             # 端到端（tests/e2e）
    make audit           # 依赖漏洞扫描（需联网）

层级流转规则见 `promotion.md`；上线检查单见 `release-checklist.md`。
