"""Seller and owner panels: the price an order item was sent at, and a log of price, stock
and visibility changes made by hand (app/panels.py).

Revision ID: 20261205_0024
Revises: 20261205_0023
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261205_0024"
down_revision: str | None = "20261205_0023"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ID = sa.BigInteger().with_variant(sa.Integer, "sqlite")


def upgrade() -> None:
    with op.batch_alter_table("reservation_requests") as table:
        table.add_column(sa.Column("unit_price", sa.Numeric(18, 2), nullable=True))
        table.add_column(sa.Column("currency", sa.String(3), nullable=True))
    # Items sent before today keep the offer's current price.
    op.execute(
        "UPDATE reservation_requests SET unit_price = (SELECT price FROM supplier_offers "
        "WHERE supplier_offers.id = reservation_requests.supplier_offer_id), "
        "currency = (SELECT currency FROM supplier_offers "
        "WHERE supplier_offers.id = reservation_requests.supplier_offer_id)"
    )
    op.create_table(
        "offer_changes",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("offer_id", ID, sa.ForeignKey("supplier_offers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("supplier_id", ID, sa.ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("field", sa.String(20), nullable=False),
        sa.Column("old_value", sa.String(40)),
        sa.Column("new_value", sa.String(40)),
        sa.Column("actor", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_offer_changes_offer_id", "offer_changes", ["offer_id"])
    op.create_index("ix_offer_changes_supplier_id", "offer_changes", ["supplier_id"])
    op.create_index("ix_offer_changes_created_at", "offer_changes", ["created_at"])


def downgrade() -> None:
    op.drop_table("offer_changes")
    with op.batch_alter_table("reservation_requests") as table:
        table.drop_column("currency")
        table.drop_column("unit_price")
