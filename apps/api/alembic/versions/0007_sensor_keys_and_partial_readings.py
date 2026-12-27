"""sensor keys, reading origin, partial readings and false alarms

Adds columns and indexes, and lets a reading have parameters without a value. The only
existing rows it writes to are the open alerts, whose owner was already told about them.

Going back is only safe if there are no partial readings: a value that was never
measured has to become 0 to fit in the old table.

Revision ID: 0007_sensor_keys
Revises: 0006_alerts_settings_sessions
Create Date: 2026-12-24
"""

from alembic import op
import sqlalchemy as sa


revision = "0007_sensor_keys"
down_revision = "0006_alerts_settings_sessions"
branch_labels = None
depends_on = None

PARAMETERS = ("temperature", "ph", "oxygen", "dissolved_oxygen", "turbidity", "nitrite", "ammonia")


def upgrade() -> None:
    op.add_column("devices", sa.Column("key_hash", sa.String(), nullable=True))
    op.add_column("devices", sa.Column("key_hint", sa.String(), nullable=True))
    op.add_column("devices", sa.Column("key_created_at", sa.DateTime(), nullable=True))
    op.add_column("devices", sa.Column("signal_dbm", sa.Integer(), nullable=True))
    op.add_column("devices", sa.Column("voltage", sa.Float(), nullable=True))
    # A sensor that was just registered has not sent anything yet.
    op.alter_column("devices", "last_seen", existing_type=sa.DateTime(), nullable=True)
    op.alter_column("devices", "battery", existing_type=sa.Integer(), nullable=True)
    op.create_index("ix_devices_key_hash", "devices", ["key_hash"], unique=True)

    for column in PARAMETERS:
        op.alter_column("measurements", column, existing_type=sa.Float(), nullable=True)
    op.add_column("measurements", sa.Column("device_id", sa.String(), nullable=True))
    # A sensor that sends the same reading again does not save it twice.
    op.create_index("ux_measurements_device_timestamp", "measurements", ["device_id", "timestamp"], unique=True)

    op.add_column("alerts", sa.Column("flags", sa.String(), nullable=True))
    op.add_column("alerts", sa.Column("outcome", sa.String(), nullable=True))
    op.add_column("alerts", sa.Column("notified_severity", sa.String(), nullable=True))
    op.execute("UPDATE alerts SET notified_severity = severity WHERE resolved = false")


def downgrade() -> None:
    op.drop_column("alerts", "notified_severity")
    op.drop_column("alerts", "outcome")
    op.drop_column("alerts", "flags")

    op.drop_index("ux_measurements_device_timestamp", table_name="measurements")
    op.drop_column("measurements", "device_id")
    for column in PARAMETERS:
        op.execute("UPDATE measurements SET {0} = 0 WHERE {0} IS NULL".format(column))
        op.alter_column("measurements", column, existing_type=sa.Float(), nullable=False)

    op.drop_index("ix_devices_key_hash", table_name="devices")
    op.execute("UPDATE devices SET battery = 0 WHERE battery IS NULL")
    op.execute("UPDATE devices SET last_seen = created_at WHERE last_seen IS NULL")
    op.alter_column("devices", "battery", existing_type=sa.Integer(), nullable=False)
    op.alter_column("devices", "last_seen", existing_type=sa.DateTime(), nullable=False)
    op.drop_column("devices", "voltage")
    op.drop_column("devices", "signal_dbm")
    op.drop_column("devices", "key_created_at")
    op.drop_column("devices", "key_hint")
    op.drop_column("devices", "key_hash")
