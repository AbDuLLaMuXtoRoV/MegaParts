"""VIN layer 2: the car behind each VIN (cache), VIN patterns, and customers' answers.

Revision ID: 20261108_0014
Revises: 20261108_0013
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261108_0014"
down_revision: str | None = "20261108_0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _car_columns() -> list[sa.Column]:
    return [
        sa.Column("make", sa.String(120)),
        sa.Column("model", sa.String(200)),
        sa.Column("trim", sa.String(200)),
        sa.Column("body", sa.String(30)),
        sa.Column("engine_l", sa.Numeric(4, 1)),
        sa.Column("fuel", sa.String(30)),
        sa.Column("vehicle_id", sa.String(64), sa.ForeignKey("vehicles.id", ondelete="SET NULL")),
    ]


def upgrade() -> None:
    op.add_column("vin_lookups", sa.Column("decoded_by", sa.String(20)))
    op.add_column("vin_lookups", sa.Column("model", sa.String(200)))
    op.create_index("ix_vin_lookups_decoded_by", "vin_lookups", ["decoded_by"])

    op.create_table(
        "vin_cache",
        sa.Column("vin", sa.String(17), primary_key=True),
        sa.Column("source", sa.String(20)),
        *_car_columns(),
        sa.Column("model_year", sa.Integer()),
        sa.Column("cylinders", sa.Integer()),
        sa.Column("drive", sa.String(30)),
        sa.Column("transmission", sa.String(30)),
        sa.Column("plant_country", sa.String(2)),
        sa.Column("vpic_checked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("vpic_raw", sa.JSON()),
        sa.Column("confirmed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "vds_patterns",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("key", sa.String(9), nullable=False),
        *_car_columns(),
        sa.Column("year_from", sa.Integer()),
        sa.Column("year_to", sa.Integer()),
        sa.Column("votes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sources", sa.String(100)),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("key", "make", "model", name="uq_vds_patterns_key_car"),
    )
    op.alter_column("vds_patterns", "make", nullable=False)
    op.alter_column("vds_patterns", "model", nullable=False)
    op.create_index("ix_vds_patterns_key", "vds_patterns", ["key"])
    op.create_table(
        "vin_feedback",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("vin", sa.String(17), nullable=False),
        sa.Column("pattern_key", sa.String(9), nullable=False),
        sa.Column("session_id", sa.String(100)),
        sa.Column("shown_source", sa.String(20)),
        sa.Column("shown_car", sa.String(300)),
        sa.Column("correct", sa.Boolean()),
        sa.Column("make", sa.String(120)),
        sa.Column("model", sa.String(200)),
        sa.Column("model_year", sa.Integer()),
        sa.Column("vehicle_id", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    for column in ("vin", "pattern_key", "session_id", "created_at"):
        op.create_index(f"ix_vin_feedback_{column}", "vin_feedback", [column])


def downgrade() -> None:
    op.drop_table("vin_feedback")
    op.drop_table("vds_patterns")
    op.drop_table("vin_cache")
    op.drop_index("ix_vin_lookups_decoded_by", "vin_lookups")
    op.drop_column("vin_lookups", "model")
    op.drop_column("vin_lookups", "decoded_by")
