"""Sign in with an SMS code: the codes sent, hashed, with what limits are counted on
(app/sms_login.py).

Revision ID: 20261208_0026
Revises: 20261205_0025
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261208_0026"
down_revision: str | None = "20261205_0025"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ID = sa.BigInteger().with_variant(sa.Integer, "sqlite")


def upgrade() -> None:
    op.create_table(
        "sms_codes",
        sa.Column("token", sa.String(64), primary_key=True),
        sa.Column("phone", sa.String(20), nullable=False),
        sa.Column("purpose", sa.String(10), nullable=False, server_default="LOGIN"),
        sa.Column("customer_id", ID, sa.ForeignKey("customers.id", ondelete="CASCADE")),
        sa.Column("status", sa.String(10), nullable=False, server_default="SENT"),
        sa.Column("code_hash", sa.String(128), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("client_ip", sa.String(64)),
        sa.Column("session_id", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sms_codes_phone", "sms_codes", ["phone"])
    op.create_index("ix_sms_codes_client_ip", "sms_codes", ["client_ip"])
    op.create_index("ix_sms_codes_created_at", "sms_codes", ["created_at"])


def downgrade() -> None:
    op.drop_table("sms_codes")
