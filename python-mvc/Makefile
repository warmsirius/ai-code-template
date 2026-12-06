# 门禁统一入口：本地直接执行（当前 CI 方案 = 本地命令 + 人工按检查单确认）
# 前提：已安装 uv（https://docs.astral.sh/uv/）

.PHONY: dev lint test integration e2e audit build migrate migrate-rollback deploy

dev:              ## 本地启动（热重载）
	uv run uvicorn --app-dir src app.main:app --reload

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

migrate:          ## 部署步骤：执行迁移（由发布人显式执行，禁止应用启动时自动迁移）
	uv run alembic upgrade head

migrate-rollback: ## 回滚一步迁移
	uv run alembic downgrade -1

deploy:           ## make deploy env=staging（部署形态未定，暂为占位）
	@echo "TODO: 部署形态未定，deploy/ 下仅有环境配置"
