"""The Telegram app (app/tg_app.py): whether a buyer wants order news in the bot, and the
language the bot writes to them in.

Revision ID: 20261208_0027
Revises: 20261208_0026
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261208_0027"
down_revision: str | None = "20261208_0026"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("customers", sa.Column("telegram_notify", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("customers", sa.Column("language", sa.String(5)))


def downgrade() -> None:
    op.drop_column("customers", "language")
    op.drop_column("customers", "telegram_notify")
