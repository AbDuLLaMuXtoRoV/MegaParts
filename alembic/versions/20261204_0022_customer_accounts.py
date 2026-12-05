"""Customer accounts: phone and password, saved addresses, cars and favourite sellers; orders
and reservations linked to the account (app/accounts.py).

Revision ID: 20261204_0022
Revises: 20261203_0021
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261204_0022"
down_revision: str | None = "20261203_0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ID = sa.BigInteger().with_variant(sa.Integer, "sqlite")
NOW = sa.text("CURRENT_TIMESTAMP")


def upgrade() -> None:
    op.create_table(
        "customers",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("phone", sa.String(20), nullable=False, unique=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("password_hash", sa.String(300), nullable=False),
        sa.Column("phone_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("session_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("garage", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("favourite_sellers", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "customer_addresses",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("customer_id", ID, sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(60)),
        sa.Column("region", sa.String(100), nullable=False),
        sa.Column("district", sa.String(150), nullable=False),
        sa.Column("street", sa.String(300), nullable=False),
        sa.Column("building", sa.String(50), nullable=False),
        sa.Column("apartment", sa.String(50)),
        sa.Column("details", sa.Text()),
        sa.Column("courier_note", sa.Text()),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
    )
    op.create_index("ix_customer_addresses_customer_id", "customer_addresses", ["customer_id"])
    for table in ("reservation_requests", "orders"):
        op.add_column(table, sa.Column("customer_id", ID, sa.ForeignKey(
            "customers.id", ondelete="SET NULL", name=f"fk_{table}_customer"), nullable=True))
        op.create_index(f"ix_{table}_customer_id", table, ["customer_id"])


def downgrade() -> None:
    for table in ("orders", "reservation_requests"):
        op.drop_index(f"ix_{table}_customer_id", table)
        op.drop_constraint(f"fk_{table}_customer", table, type_="foreignkey")
        op.drop_column(table, "customer_id")
    op.drop_table("customer_addresses")
    op.drop_table("customers")
