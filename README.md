# ai-code-template

企业生产级 Python 项目模板：两种代码分层（MVC / DDD）共享同一套**上线标准**——四环境层级流转、三道门禁、可执行检查单。

## 目录结构

```
shared/                                # 共享层：生成项目时平铺到项目根
├── docs/promotion.md                  #   层级流转规则（dev→test→staging→prod 与门禁）
├── docs/release-checklist.md          #   上线标准检查单（门禁③的实体）
├── deploy/{dev,test,staging,prod}/    #   部署参数占位（密钥一律走环境变量）
└── .gitignore                         #   生成项目的 gitignore

python-mvc/                            # 模板一：MVC 分层
├── docs/development.md                #   MVC 开发指南（起环境/新增功能/删示例）
├── src/{app,controllers,services,models,schemas,core}
├── tests/{unit,integration,e2e}      #   三级测试目录绑定三道门禁
├── migrations/                        #   Alembic（部署工件，与 src/tests 平级）
├── config/{dev,test,staging,prod}.yaml  # 每环境非密配置
├── Makefile                           #   门禁命令入口
└── pyproject.toml

python-ddd/                            # 模板二：DDD 分层，结构同上
├── docs/development.md                #   DDD 开发指南（分层装配与文件清单）
└── 仅 src/ 分层不同：domain/application/infrastructure/interfaces + app 组合根
```

## 快速开始

```bash
./scaffold.sh my-service --mvc          # 或 --ddd
cd my-service
cp .env.example .env
uv sync
make db-up                              # 一键起本地 PostgreSQL（本机已装可跳过）
make migrate                           # dev/test 线迁移建表（migrations/dev）
make dev
```

生成项目 = 所选模板 + shared/ 平铺 + 项目身份改写（pyproject / PROJECT_NAME / README）+ 独立 git 仓库。

## 层级与门禁

```
dev ──①──> test ──②──> staging ──③──> prod
```

| 门禁 | 命令 | 放行条件 |
|------|------|---------|
| ① dev→test | `make lint && make test && make build && make migration-check` | 全绿方可合并主干 |
| ② test→staging | `make integration && make audit` | 通过 + QA 签字 |
| ③ staging→prod | `make e2e` + 检查单 + `make migrate-prod` → 验证 `/{项目名}/readyz` | 失败即 `make migrate-prod-rollback` |

规则细节见 `docs/promotion.md`。两条红线：**禁止应用启动时自动迁移**；**密钥不入仓**。

## 配置分层

| 层 | 内容 | 优先级 |
|----|------|--------|
| 环境变量 | 密钥（`APP_DATABASE_URL` 等），平台注入 | 最高 |
| `.env` | 本地开发（gitignore，不进真实环境） | 中 |
| `config/{env}.yaml` | 每环境非密配置（debug / log_level） | 最低 |

`APP_ENV` 决定加载哪份 yaml；完整优先级：真实环境变量 > `.env` > yaml > 代码默认值。

## 上线标准

六块：质量门禁 / 安全门禁 / 发布件 / 数据库变更 / 可观测性 / 回滚——逐项见 `docs/release-checklist.md`。

## 选哪个模板

- **MVC**：中小服务、快速迭代、团队熟悉经典三层——请求 → 控制器 → 业务 → 模型，上手最快
- **DDD**：业务规则复杂、长期演进——领域层零框架依赖，依赖单向向内；代价是多一层实体↔ORM 映射

## 命令速查

| 命令 | 作用 |
|------|------|
| `make dev` | 本地启动（热重载） |
| `make lint` | ruff + mypy |
| `make test` | 单测 + 覆盖率 ≥80% |
| `make integration` / `make e2e` | 门禁②③测试 |
| `make audit` | 依赖漏洞扫描 |
| `make build` | 构建发布件 |
| `make migrate` / `make migrate-rollback` | dev/test 线执行 / 回滚迁移 |
| `make migrate-prod` / `make migrate-prod-rollback` | 发布线执行 / 回滚（发布人显式执行） |
