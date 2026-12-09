"""sample_items 表：脚手架示例（sample 前缀标识，可整组删除）的初始迁移

Revision ID: 0001
Revises:
Create Date: 手写示例；后续用 `uv run alembic revision --autogenerate -m "..."` 生成
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sample_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("price_cents", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sample_items")),
    )


def downgrade() -> None:
    op.drop_table("sample_items")
