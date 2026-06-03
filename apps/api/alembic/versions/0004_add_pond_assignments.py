"""add pond_assignments table

Revision ID: 0004_add_pond_assignments
Revises: 0003_add_is_active_to_users
Create Date: 2026-06-03
"""

from alembic import op
import sqlalchemy as sa


revision = "0004_add_pond_assignments"
down_revision = "0003_add_is_active_to_users"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pond_assignments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("pond_id", sa.String(), nullable=False),
        sa.Column("role", sa.String(), nullable=False, server_default="technician"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["pond_id"], ["ponds.pond_id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "pond_id", name="uq_pond_assignment"),
    )
    op.create_index("ix_pond_assignments_id", "pond_assignments", ["id"])
    op.create_index("ix_pond_assignments_user_id", "pond_assignments", ["user_id"])
    op.create_index("ix_pond_assignments_pond_id", "pond_assignments", ["pond_id"])


def downgrade() -> None:
    op.drop_index("ix_pond_assignments_pond_id", table_name="pond_assignments")
    op.drop_index("ix_pond_assignments_user_id", table_name="pond_assignments")
    op.drop_index("ix_pond_assignments_id", table_name="pond_assignments")
    op.drop_table("pond_assignments")
