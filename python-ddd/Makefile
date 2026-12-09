# 门禁统一入口：本地直接执行（当前 CI 方案 = 本地命令 + 人工按检查单确认）
# 前提：已安装 uv（https://docs.astral.sh/uv/）

.PHONY: dev lint test integration e2e audit build deploy db-up db-down db-reset \
	migrate migrate-rollback migration migration-check migrate-prod migrate-prod-rollback migration-prod db-diff

dev:              ## 本地启动（热重载）
	uv run uvicorn --app-dir src app.main:app --reload

db-up:            ## 一键起本地开发数据库（docker compose，数据在具名卷）
	docker compose up -d

db-down:          ## 停本地开发数据库（容器移除、数据卷保留）
	docker compose down

db-reset:         ## 连数据卷一起清空本地开发数据库
	docker compose down -v

migrate:          ## dev/test 线执行迁移（migrations/dev，保数据 ALTER）
	uv run alembic upgrade head

migrate-rollback: ## dev/test 线回滚一步
	uv run alembic downgrade -1

migration:        ## dev/test 线自动生成迁移：make migration m="add x to y"
	uv run alembic revision --autogenerate -m "$(m)"

migration-check: ## 门禁① 迁移一致性：先应用迁移到 head，再校验模型与迁移无漂移（前置 make db-up）
	uv run alembic upgrade head
	uv run alembic check

migrate-prod:     ## 发布线（staging/prod）：执行迁移，由发布人显式执行，禁止应用启动时自动迁移
	uv run alembic -n alembic_prod upgrade head

migrate-prod-rollback: ## 发布线回滚一步
	uv run alembic -n alembic_prod downgrade -1

migration-prod:   ## 发布线自动生成迁移：APP_DATABASE_URL 指向 staging 同构库后 make migration-prod m="..."
	uv run alembic -n alembic_prod revision --autogenerate -m "$(m)"

db-diff:          ## 双线结构差异检查（A=APP_DATABASE_URL，B=APP_STAGING_DATABASE_URL；有差异退出码 1）
	uv run python scripts/db_diff.py

lint:             ## 门禁① lint + 类型检查
	uv run ruff check src tests
	uv run mypy src

test:             ## 门禁① 单元测试 + 覆盖率不低于 80%
	uv run pytest tests/unit --cov=src --cov-fail-under=80

integration:      ## 门禁② 集成/回归测试
	uv run pytest tests/integration

e2e:              ## 门禁③ 端到端测试
	uv run pytest tests/e2e

audit:            ## 门禁② 依赖漏洞扫描（uvx 临时执行，不污染项目依赖，需联网）
	uvx pip-audit

build:            ## 门禁① 构建发布件
	uv build

deploy:           ## make deploy env=staging（部署形态未定，暂为占位）
	@echo "TODO: 部署形态未定，deploy/ 下仅有环境配置"
