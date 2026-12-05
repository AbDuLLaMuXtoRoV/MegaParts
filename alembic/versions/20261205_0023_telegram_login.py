"""Log in with Telegram: the account's Telegram id, accounts without a password, and the
one-time logins the bot confirms with a code (app/telegram_login.py).

Revision ID: 20261205_0023
Revises: 20261204_0022
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261205_0023"
down_revision: str | None = "20261204_0022"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ID = sa.BigInteger().with_variant(sa.Integer, "sqlite")


def upgrade() -> None:
    with op.batch_alter_table("customers") as table:
        table.add_column(sa.Column("telegram_id", sa.BigInteger(), nullable=True))
        table.add_column(sa.Column("telegram_username", sa.String(64), nullable=True))
        table.alter_column("password_hash", existing_type=sa.String(300), nullable=True)
        table.create_unique_constraint("uq_customers_telegram_id", ["telegram_id"])
    op.create_table(
        "telegram_logins",
        sa.Column("token", sa.String(64), primary_key=True),
        sa.Column("session_id", sa.String(100)),
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("telegram_id", sa.BigInteger()),
        sa.Column("customer_id", ID, sa.ForeignKey("customers.id", ondelete="CASCADE")),
        sa.Column("code_hash", sa.String(128)),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_telegram_logins_telegram_id", "telegram_logins", ["telegram_id"])


def downgrade() -> None:
    op.drop_table("telegram_logins")
    # Accounts made through Telegram have no password; they cannot survive the downgrade.
    op.execute("DELETE FROM customers WHERE password_hash IS NULL")
    with op.batch_alter_table("customers") as table:
        table.drop_constraint("uq_customers_telegram_id", type_="unique")
        table.alter_column("password_hash", existing_type=sa.String(300), nullable=False)
        table.drop_column("telegram_username")
        table.drop_column("telegram_id")
