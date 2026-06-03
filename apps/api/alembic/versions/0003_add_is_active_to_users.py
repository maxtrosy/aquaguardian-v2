"""add is_active to users

Revision ID: 0003_add_is_active_to_users
Revises: 0002_add_engine_to_measurements
Create Date: 2026-06-03
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_add_is_active_to_users"
down_revision = "0002_add_engine_to_measurements"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
    )


def downgrade() -> None:
    op.drop_column("users", "is_active")
