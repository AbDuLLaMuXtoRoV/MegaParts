"""A note on an OEM suggestion: why a code from a file was offered (app/oem_corrections.py).

Revision ID: 20261126_0020
Revises: 20261126_0019
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261126_0020"
down_revision: str | None = "20261126_0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("oem_suggestions", sa.Column("note", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("oem_suggestions", "note")
