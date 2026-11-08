"""Layer 5: links between part numbers, and staff spot checks of matches.

Revision ID: 20261109_0016
Revises: 20261108_0015
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261109_0016"
down_revision: str | None = "20261108_0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cross_refs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("brand_a", sa.String(120)),
        sa.Column("brand_a_key", sa.String(120), nullable=False, server_default=""),
        sa.Column("number_a", sa.String(200), nullable=False),
        sa.Column("norm_a", sa.String(200), nullable=False),
        sa.Column("brand_b", sa.String(120)),
        sa.Column("brand_b_key", sa.String(120), nullable=False, server_default=""),
        sa.Column("number_b", sa.String(200), nullable=False),
        sa.Column("norm_b", sa.String(200), nullable=False),
        sa.Column("link_type", sa.String(20), nullable=False),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("supplier_id", sa.BigInteger(), sa.ForeignKey("suppliers.id", ondelete="SET NULL")),
        sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
        sa.Column("note", sa.String(300)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("norm_a", "brand_a_key", "norm_b", "brand_b_key", "link_type", name="uq_cross_refs_link"),
    )
    for column in ("norm_a", "norm_b", "status"):
        op.create_index(f"ix_cross_refs_{column}", "cross_refs", [column])
    op.create_table(
        "cross_ref_checks",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("number", sa.String(200), nullable=False),
        sa.Column("norm", sa.String(200), nullable=False),
        sa.Column("product_id", sa.String(64), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(20)),
        sa.Column("links", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("verdict", sa.String(10), nullable=False),
        sa.Column("checked_by", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("norm", "product_id", name="uq_cross_ref_checks_match"),
    )
    op.create_index("ix_cross_ref_checks_norm", "cross_ref_checks", ["norm"])
    op.create_index("ix_cross_ref_checks_product_id", "cross_ref_checks", ["product_id"])


def downgrade() -> None:
    op.drop_table("cross_ref_checks")
    op.drop_table("cross_refs")
