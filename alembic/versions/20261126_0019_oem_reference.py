"""Tables for a parts catalogue file (app/oem_reference.py), which checks sellers' OEM codes.
The file is loaded with `python -m app.oem_reference load`; it is not in the repository.

Revision ID: 20261126_0019
Revises: 20261115_0018
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261126_0019"
down_revision: str | None = "20261115_0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "oem_reference_parts",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("part_type", sa.String(200), nullable=False),
        sa.Column("brand", sa.String(120), nullable=False),
        sa.Column("article", sa.String(120), nullable=False),
        sa.Column("cars", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(300)),
    )
    op.create_table(
        "oem_reference_codes",
        sa.Column("normalized_code", sa.String(60), primary_key=True),
        sa.Column(
            "part_id", sa.String(64),
            sa.ForeignKey("oem_reference_parts.id", ondelete="CASCADE"), primary_key=True,
        ),
        sa.Column("code", sa.String(60), nullable=False),
    )
    op.create_index("ix_oem_reference_codes_part_id", "oem_reference_codes", ["part_id"])


def downgrade() -> None:
    op.drop_index("ix_oem_reference_codes_part_id", table_name="oem_reference_codes")
    op.drop_table("oem_reference_codes")
    op.drop_table("oem_reference_parts")
