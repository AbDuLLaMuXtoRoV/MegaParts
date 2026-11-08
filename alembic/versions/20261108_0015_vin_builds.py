"""VIN layer 3: exact builds from the paid provider, and every paid call.

Revision ID: 20261108_0015
Revises: 20261108_0014
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261108_0015"
down_revision: str | None = "20261108_0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "vin_builds",
        sa.Column("vin", sa.String(17), primary_key=True),
        sa.Column("provider", sa.String(20), nullable=False, server_default="17VIN"),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("exact", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("epc", sa.String(60)),
        sa.Column("epc_id", sa.String(60)),
        sa.Column("make", sa.String(120)),
        sa.Column("model", sa.String(200)),
        sa.Column("model_year", sa.Integer()),
        sa.Column("trim", sa.String(200)),
        sa.Column("description", sa.String(500)),
        sa.Column("body", sa.String(30)),
        sa.Column("engine_code", sa.String(60)),
        sa.Column("engine_l", sa.Numeric(4, 1)),
        sa.Column("fuel", sa.String(30)),
        sa.Column("drive", sa.String(30)),
        sa.Column("transmission", sa.String(30)),
        sa.Column("transmission_text", sa.String(200)),
        sa.Column("transmission_code", sa.String(60)),
        sa.Column("chassis_code", sa.String(60)),
        sa.Column("model_code", sa.String(100)),
        sa.Column("build_date", sa.String(8)),
        sa.Column("options", sa.JSON()),
        sa.Column("raw", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_vin_builds_status", "vin_builds", ["status"])
    op.create_table(
        "vin_paid_calls",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("vin", sa.String(17)),
        sa.Column("session_id", sa.String(100)),
        sa.Column("provider", sa.String(20), nullable=False, server_default="17VIN"),
        sa.Column("endpoint", sa.String(10), nullable=False),
        sa.Column("code", sa.Integer()),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    for column in ("vin", "session_id", "status", "created_at"):
        op.create_index(f"ix_vin_paid_calls_{column}", "vin_paid_calls", [column])


def downgrade() -> None:
    op.drop_table("vin_paid_calls")
    op.drop_table("vin_builds")
