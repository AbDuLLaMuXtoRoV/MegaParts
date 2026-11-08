"""VIN rules (layer 1): maker codes and a log of every VIN customers enter.

Revision ID: 20261108_0013
Revises: 20261026_0012
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261108_0013"
down_revision: str | None = "20261026_0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    wmi = op.create_table(
        "wmi",
        sa.Column("code", sa.String(6), primary_key=True),
        sa.Column("make", sa.String(120)),
        sa.Column("manufacturer", sa.String(200)),
        sa.Column("country", sa.String(2)),
        sa.Column("vehicle_type", sa.String(120)),
        sa.Column("source", sa.String(20), nullable=False, server_default="VPIC"),
        sa.Column("note", sa.Text()),
    )
    op.create_table(
        "vin_lookups",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.String(100)),
        sa.Column("source", sa.String(30)),
        sa.Column("raw_input", sa.String(60), nullable=False),
        sa.Column("vin", sa.String(17)),
        sa.Column("valid", sa.Boolean(), nullable=False),
        sa.Column("problem", sa.String(20)),
        sa.Column("check_digit", sa.String(10)),
        sa.Column("wmi", sa.String(6)),
        sa.Column("make", sa.String(120)),
        sa.Column("country", sa.String(2)),
        sa.Column("model_year", sa.Integer()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    for column in ("session_id", "vin", "valid", "wmi", "created_at"):
        op.create_index(f"ix_vin_lookups_{column}", "vin_lookups", [column])

    from app.vin import read_wmi_files

    op.bulk_insert(wmi, read_wmi_files())


def downgrade() -> None:
    op.drop_table("vin_lookups")
    op.drop_table("wmi")
