"""VIN patterns from the Chevrolet VIN list (app/data/vds_seed.csv), so UzAuto and GM Korea
cars are decoded without the customer picking them.

Revision ID: 20261115_0018
Revises: 20261109_0017
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261115_0018"
down_revision: str | None = "20261109_0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

patterns = sa.table(
    "vds_patterns",
    sa.column("id", sa.BigInteger()), sa.column("key", sa.String()), sa.column("make", sa.String()),
    sa.column("model", sa.String()), sa.column("engine_l", sa.Numeric(4, 1)),
    sa.column("year_from", sa.Integer()), sa.column("year_to", sa.Integer()),
    sa.column("vehicle_id", sa.String()), sa.column("votes", sa.Integer()), sa.column("sources", sa.String()),
)


def _sources(text: str | None, add: str | None = None, remove: str | None = None) -> str:
    sources = {*filter(None, (text or "").split(",")), *filter(None, [add])} - {remove}
    return ",".join(sorted(sources))


def _existing(connection, row):
    return connection.execute(
        sa.select(patterns).where(
            patterns.c.key == row["key"], patterns.c.make == row["make"], patterns.c.model == row["model"]
        )
    ).first()


def upgrade() -> None:
    from app.vin_cars import read_pattern_seed

    connection = op.get_bind()
    vehicles = set(connection.execute(sa.text("SELECT id FROM vehicles")).scalars())
    for row in read_pattern_seed():
        # A catalogue without that generation still gets the pattern; the model then finds the car.
        row["vehicle_id"] = row["vehicle_id"] if row["vehicle_id"] in vehicles else None
        found = _existing(connection, row)
        if found is None:
            connection.execute(patterns.insert().values(**row))
            continue
        # Customers already voted for this car: the list's VINs add their votes.
        connection.execute(patterns.update().where(patterns.c.id == found.id).values(
            votes=found.votes + row["votes"], sources=_sources(found.sources, add="FILE"),
            engine_l=found.engine_l or row["engine_l"], vehicle_id=found.vehicle_id or row["vehicle_id"],
            year_from=min(filter(None, (found.year_from, row["year_from"]))),
            year_to=max(filter(None, (found.year_to, row["year_to"]))),
        ))


def downgrade() -> None:
    from app.vin_cars import read_pattern_seed

    connection = op.get_bind()
    for row in read_pattern_seed():
        found = _existing(connection, row)
        if found is None or "FILE" not in (found.sources or "").split(","):
            continue
        sources = _sources(found.sources, remove="FILE")
        if not sources:
            connection.execute(patterns.delete().where(patterns.c.id == found.id))
        else:
            connection.execute(patterns.update().where(patterns.c.id == found.id).values(
                votes=max(found.votes - row["votes"], 0), sources=sources,
            ))
