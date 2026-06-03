"""add engine column to measurements

Revision ID: 0002_add_engine_to_measurements
Revises: 0001_create_initial_schema
Create Date: 2026-06-03
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_add_engine_to_measurements"
down_revision = "0001_create_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "measurements",
        sa.Column("engine", sa.String(), nullable=False, server_default="rules-fallback"),
    )


def downgrade() -> None:
    op.drop_column("measurements", "engine")
