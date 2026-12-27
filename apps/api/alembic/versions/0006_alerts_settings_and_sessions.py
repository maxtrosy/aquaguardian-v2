"""grouped alerts, stored notification settings and session expiry

Only adds columns and indexes: no existing row is changed or deleted.

Revision ID: 0006_alerts_settings_sessions
Revises: 0005_add_admin_user_management
Create Date: 2026-12-24
"""

from alembic import op
import sqlalchemy as sa


revision = "0006_alerts_settings_sessions"
down_revision = "0005_add_admin_user_management"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("password_changed_at", sa.DateTime(), nullable=True))

    op.add_column("measurements", sa.Column("flags", sa.String(), nullable=True))
    op.create_index("ix_measurements_pond_timestamp", "measurements", ["pond_id", "timestamp"])

    op.add_column("alerts", sa.Column("resolved_at", sa.DateTime(), nullable=True))
    op.add_column("alerts", sa.Column("resolved_by", sa.String(), nullable=True))
    op.add_column("alerts", sa.Column("occurrences", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("alerts", sa.Column("anomaly_score", sa.Float(), nullable=True))

    op.add_column("pond_settings", sa.Column("inference_frequency", sa.Integer(), nullable=False, server_default="15"))
    op.add_column("pond_settings", sa.Column("auto_alerts", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column(
        "pond_settings", sa.Column("email_notifications", sa.Boolean(), nullable=False, server_default=sa.false())
    )

    # The model already declared this index, but no migration ever created it.
    op.create_index("ix_devices_pond_id", "devices", ["pond_id"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_index("ix_devices_pond_id", table_name="devices")
    op.drop_column("pond_settings", "email_notifications")
    op.drop_column("pond_settings", "auto_alerts")
    op.drop_column("pond_settings", "inference_frequency")
    op.drop_column("alerts", "anomaly_score")
    op.drop_column("alerts", "occurrences")
    op.drop_column("alerts", "resolved_by")
    op.drop_column("alerts", "resolved_at")
    op.drop_index("ix_measurements_pond_timestamp", table_name="measurements")
    op.drop_column("measurements", "flags")
    op.drop_column("users", "password_changed_at")
