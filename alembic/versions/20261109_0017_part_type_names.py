"""Layer 6: Uzbek Cyrillic names for part types, and who reviewed the names.

Revision ID: 20261109_0017
Revises: 20261109_0016
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from app.normalization import uzbek_cyrillic

revision: str = "20261109_0017"
down_revision: str | None = "20261109_0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("categories", sa.Column("name_uz_cyrl", sa.String(300)))
    op.add_column("categories", sa.Column("names_reviewed_at", sa.DateTime(timezone=True)))
    op.add_column("categories", sa.Column("names_reviewed_by", sa.String(100)))
    op.add_column("categories", sa.Column("names_updated_at", sa.DateTime(timezone=True)))
    connection = op.get_bind()
    for category_id, name_uz in connection.execute(sa.text("SELECT id, name_uz FROM categories")).all():
        connection.execute(
            sa.text("UPDATE categories SET name_uz_cyrl = :name WHERE id = :id"),
            {"name": uzbek_cyrillic(name_uz), "id": category_id},
        )


def downgrade() -> None:
    for column in ("names_updated_at", "names_reviewed_by", "names_reviewed_at", "name_uz_cyrl"):
        op.drop_column("categories", column)
