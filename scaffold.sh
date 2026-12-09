#!/usr/bin/env bash
# 从模板生成新项目：复制所选模板 + 平铺 shared/ + 改写项目身份 + git init
# 用法: ./scaffold.sh <项目名> --mvc|--ddd [目标目录]
set -euo pipefail

usage() {
  echo "用法: ./scaffold.sh <项目名> --mvc|--ddd [目标目录]  # 目标目录缺省 = ./<项目名>" >&2
  exit 1
}

[[ $# -ge 2 ]] || usage
NAME="$1"
KIND="$2"
DEST="${3:-./$NAME}"

[[ "$NAME" =~ ^[a-z][a-z0-9-]*$ ]] || { echo "错误: 项目名须为小写字母开头、只含小写字母数字连字符: $NAME" >&2; exit 1; }
case "$KIND" in
  --mvc) TEMPLATE="python-mvc" ;;
  --ddd) TEMPLATE="python-ddd" ;;
  *) usage ;;
esac
[[ -e "$DEST" ]] && { echo "错误: 目标目录已存在: $DEST" >&2; exit 1; }

ROOT="$(cd "$(dirname "$0")" && pwd)"

# ① 复制模板（排除本机验证残留，.env 不进新项目）
rsync -a \
  --exclude '.venv' --exclude '.env' --exclude '__pycache__' \
  --exclude '.pytest_cache' --exclude '.mypy_cache' --exclude '.ruff_cache' \
  --exclude '.coverage' --exclude 'dist' --exclude 'logs' \
  "$ROOT/$TEMPLATE/" "$DEST/"

# ② 平铺 shared/（Makefile 与模板专属 docs/development.md 已随 ① 复制）
# 注意：$DEST/docs 此时已存在（模板自带），必须拷内容而非整目录，否则会嵌套成 docs/docs
mkdir -p "$DEST/docs"
cp "$ROOT"/shared/docs/*.md "$DEST/docs/"
cp -R "$ROOT/shared/deploy" "$DEST/deploy"
cp "$ROOT/shared/.gitignore" "$DEST/.gitignore"

# ③ 改写项目身份（pyproject / .env.example / config.py 默认值）
perl -pi -e "s/^name = \"app-(?:mvc|ddd)\"/name = \"$NAME\"/" "$DEST/pyproject.toml"
perl -pi -e "s/^description = .*/description = \"${NAME}（由 ai-code-template 生成）\"/" "$DEST/pyproject.toml"
perl -pi -e "s/^PROJECT_NAME=.*/PROJECT_NAME=$NAME/" "$DEST/.env.example"
CONFIG_PY="$DEST/src/core/config.py"
[[ -f "$CONFIG_PY" ]] || CONFIG_PY="$DEST/src/shared/config.py"
perl -pi -e "s/default=\"app-(?:mvc|ddd)\"/default=\"$NAME\"/" "$CONFIG_PY"

# ④ 生成项目的 README
cat > "$DEST/README.md" <<EOF
# $NAME

由 ai-code-template（${KIND#-} 模板）生成的生产级 Python 服务。

## 启动

    cp .env.example .env
    uv sync
    make db-up      # 一键起本地 PostgreSQL（compose.yaml；本机已装 PG 可跳过）
    make migrate    # dev/test 线迁移建表（migrations/dev）
    make dev

## 规则文档

- 开发指南（如何新增功能）：docs/development.md
- 层级流转与门禁：docs/promotion.md
- 上线标准检查单：docs/release-checklist.md
EOF

# ⑤ 独立 git 仓库
(cd "$DEST" && git init -q && git add -A && git commit -qm "chore: 从 ai-code-template ($TEMPLATE) 生成项目")

echo "✓ 项目已生成: $DEST"
echo "下一步:"
echo "  cd $DEST"
echo "  cp .env.example .env"
echo "  uv sync && make lint && make test"
echo "  make db-up && make migrate && make dev   # 本机已有 PG 则改 .env 后直接 migrate"
