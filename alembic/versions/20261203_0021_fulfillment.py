"""Delivery and self-pickup: orders split into one part per seller, each delivered by courier
or collected by the buyer with its own status (app/fulfillment.py).

Revision ID: 20261203_0021
Revises: 20261126_0020
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261203_0021"
down_revision: str | None = "20261126_0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ID = sa.BigInteger().with_variant(sa.Integer, "sqlite")
NOW = sa.text("CURRENT_TIMESTAMP")


def upgrade() -> None:
    op.add_column("suppliers", sa.Column("portal_token", sa.String(64), nullable=True))
    op.create_unique_constraint("uq_suppliers_portal_token", "suppliers", ["portal_token"])

    op.create_table(
        "pickup_locations",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("supplier_id", ID, sa.ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("city", sa.String(200)),
        sa.Column("district", sa.String(200)),
        sa.Column("phone", sa.String(50)),
        sa.Column("work_hours", sa.String(200)),
        sa.Column("latitude", sa.Numeric(9, 6)),
        sa.Column("longitude", sa.Numeric(9, 6)),
        sa.Column("map_url", sa.String(500)),
        sa.Column("instructions", sa.Text()),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("latitude IS NULL OR (latitude BETWEEN -90 AND 90)", name="ck_pickup_latitude"),
        sa.CheckConstraint("longitude IS NULL OR (longitude BETWEEN -180 AND 180)", name="ck_pickup_longitude"),
    )
    op.create_index("ix_pickup_locations_supplier_id", "pickup_locations", ["supplier_id"])
    op.create_index("ix_pickup_locations_is_active", "pickup_locations", ["is_active"])

    op.create_table(
        "delivery_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fee", sa.Numeric(18, 2), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(3), nullable=False, server_default="UZS"),
        sa.Column("min_prep_hours", sa.Integer(), nullable=False, server_default="24"),
        sa.Column("days_ahead", sa.Integer(), nullable=False, server_default="14"),
        sa.Column("weekdays", sa.String(7), nullable=False, server_default="123456"),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("fee >= 0", name="ck_delivery_fee"),
        sa.CheckConstraint("min_prep_hours >= 0", name="ck_delivery_prep"),
        sa.CheckConstraint("days_ahead BETWEEN 1 AND 60", name="ck_delivery_days_ahead"),
    )
    op.create_table(
        "delivery_time_slots",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("start_time", sa.String(5), nullable=False),
        sa.Column("end_time", sa.String(5), nullable=False),
        sa.Column("weekdays", sa.String(7), nullable=False, server_default="1234567"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.CheckConstraint("start_time < end_time", name="ck_delivery_slot_order"),
    )
    op.create_table(
        "delivery_closed_dates",
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("reason", sa.String(200)),
    )
    op.create_table(
        "orders",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("number", sa.String(20), unique=True),
        sa.Column("session_id", sa.String(100), nullable=False),
        sa.Column("basket_id", sa.String(40), nullable=False, unique=True),
        sa.Column("customer_name", sa.String(200), nullable=False),
        sa.Column("phone", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="OPEN"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_orders_session_id", "orders", ["session_id"])
    op.create_index("ix_orders_status", "orders", ["status"])
    op.create_index("ix_orders_created_at", "orders", ["created_at"])
    op.create_table(
        "delivery_addresses",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("order_id", ID, sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("region", sa.String(100), nullable=False),
        sa.Column("district", sa.String(150), nullable=False),
        sa.Column("street", sa.String(300), nullable=False),
        sa.Column("building", sa.String(50), nullable=False),
        sa.Column("apartment", sa.String(50)),
        sa.Column("details", sa.Text()),
        sa.Column("courier_note", sa.Text()),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "fulfillment_groups",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("order_id", ID, sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("supplier_id", ID, sa.ForeignKey("suppliers.id"), nullable=False),
        sa.Column("method", sa.String(20), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("pickup_location_id", ID, sa.ForeignKey("pickup_locations.id", ondelete="SET NULL")),
        sa.Column("preferred_date", sa.Date()),
        sa.Column("time_slot_id", ID, sa.ForeignKey("delivery_time_slots.id", ondelete="SET NULL")),
        sa.Column("time_slot_label", sa.String(20)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("order_id", "supplier_id", name="uq_group_order_supplier"),
        sa.CheckConstraint("method IN ('DELIVERY', 'PICKUP')", name="ck_group_method"),
    )
    op.create_index("ix_fulfillment_groups_order_id", "fulfillment_groups", ["order_id"])
    op.create_index("ix_fulfillment_groups_supplier_id", "fulfillment_groups", ["supplier_id"])
    op.create_index("ix_fulfillment_groups_status", "fulfillment_groups", ["status"])
    op.create_index("ix_fulfillment_groups_pickup_location_id", "fulfillment_groups", ["pickup_location_id"])
    op.create_table(
        "deliveries",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("group_id", ID, sa.ForeignKey("fulfillment_groups.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("external_id", sa.String(100)),
        sa.Column("tracking_number", sa.String(100)),
        sa.Column("fee", sa.Numeric(18, 2)),
        sa.Column("currency", sa.String(3)),
        sa.Column("confirmed_date", sa.Date()),
        sa.Column("confirmed_slot", sa.String(40)),
        sa.Column("last_error", sa.Text()),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("provider", "external_id", name="uq_delivery_external"),
    )
    op.create_index("ix_deliveries_tracking_number", "deliveries", ["tracking_number"])
    op.create_table(
        "fulfillment_status_history",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("group_id", ID, sa.ForeignKey("fulfillment_groups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("actor", sa.String(20), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
    )
    op.create_index("ix_fulfillment_status_history_group_id", "fulfillment_status_history", ["group_id"])
    op.create_table(
        "delivery_webhook_events",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("event_id", sa.String(150)),
        sa.Column("signature_valid", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True)),
        sa.Column("error", sa.Text()),
        sa.UniqueConstraint("provider", "event_id", name="uq_webhook_event"),
    )
    op.create_index("ix_delivery_webhook_events_received_at", "delivery_webhook_events", ["received_at"])
    op.create_table(
        "customer_notifications",
        sa.Column("id", ID, primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.String(100), nullable=False),
        sa.Column("order_id", ID, sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("group_id", ID, sa.ForeignKey("fulfillment_groups.id", ondelete="CASCADE")),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_customer_notifications_session_id", "customer_notifications", ["session_id"])
    op.create_index("ix_customer_notifications_order_id", "customer_notifications", ["order_id"])
    op.create_index("ix_customer_notifications_created_at", "customer_notifications", ["created_at"])

    op.add_column("reservation_requests", sa.Column(
        "fulfillment_group_id", ID, sa.ForeignKey("fulfillment_groups.id", ondelete="SET NULL",
                                                  name="fk_reservation_fulfillment_group"),
        nullable=True,
    ))
    op.create_index("ix_reservation_requests_fulfillment_group_id", "reservation_requests", ["fulfillment_group_id"])

    # Monday to Saturday, morning, midday and evening; staff change them in Admin -> Delivery.
    op.execute("INSERT INTO delivery_settings (id, enabled, fee, currency, min_prep_hours, days_ahead, weekdays) "
               "VALUES (1, true, 0, 'UZS', 24, 14, '123456')")
    op.execute("INSERT INTO delivery_time_slots (start_time, end_time, weekdays, is_active, sort_order) VALUES "
               "('10:00', '13:00', '1234567', true, 1), ('13:00', '16:00', '1234567', true, 2), "
               "('16:00', '19:00', '1234567', true, 3)")


def downgrade() -> None:
    op.drop_index("ix_reservation_requests_fulfillment_group_id", "reservation_requests")
    op.drop_constraint("fk_reservation_fulfillment_group", "reservation_requests", type_="foreignkey")
    op.drop_column("reservation_requests", "fulfillment_group_id")
    for table in ("customer_notifications", "delivery_webhook_events", "fulfillment_status_history",
                  "deliveries", "fulfillment_groups", "delivery_addresses", "orders",
                  "delivery_closed_dates", "delivery_time_slots", "delivery_settings",
                  "pickup_locations"):
        op.drop_table(table)
    op.drop_constraint("uq_suppliers_portal_token", "suppliers", type_="unique")
    op.drop_column("suppliers", "portal_token")
