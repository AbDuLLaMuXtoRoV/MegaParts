"""Seller panel login: a login and password per seller instead of a private link
(app/seller_auth.py). Every private link stops working.

Revision ID: 20261205_0025
Revises: 20261205_0024
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261205_0025"
down_revision: str | None = "20261205_0024"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("suppliers") as table:
        table.add_column(sa.Column("login", sa.String(64), nullable=True))
        table.add_column(sa.Column("password_hash", sa.String(300), nullable=True))
        table.add_column(sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.false()))
        table.add_column(sa.Column("session_version", sa.Integer(), nullable=False, server_default="1"))
        table.add_column(sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
        table.create_unique_constraint("uq_suppliers_login", ["login"])
        table.drop_column("portal_token")


def downgrade() -> None:
    with op.batch_alter_table("suppliers") as table:
        table.add_column(sa.Column("portal_token", sa.String(64), nullable=True))
        table.create_unique_constraint("uq_suppliers_portal_token", ["portal_token"])
        table.drop_constraint("uq_suppliers_login", type_="unique")
        for column in ("last_login_at", "session_version", "must_change_password", "password_hash", "login"):
            table.drop_column(column)
