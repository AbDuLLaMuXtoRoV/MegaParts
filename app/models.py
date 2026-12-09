from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy import false as sa_false
from sqlalchemy import true as sa_true
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class Base(DeclarativeBase):
    pass


class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    normalized_name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    source_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    code: Mapped[str | None] = mapped_column(String(200))
    aliases: Mapped[str | None] = mapped_column(Text)
    brand_type: Mapped[str | None] = mapped_column(String(50))
    quality_tier: Mapped[str | None] = mapped_column(String(50))
    country: Mapped[str | None] = mapped_column(String(100))
    tecdoc_brand_id: Mapped[str | None] = mapped_column(String(64))
    website: Mapped[str | None] = mapped_column(String(300))
    notes: Mapped[str | None] = mapped_column(Text)

    products: Mapped[list[Product]] = relationship(back_populates="brand")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    parent_id: Mapped[str | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), index=True
    )
    name_uz: Mapped[str] = mapped_column(String(300))
    name_ru: Mapped[str | None] = mapped_column(String(300))
    name_en: Mapped[str | None] = mapped_column(String(300))
    # Layer 6: the fourth name, Uzbek in Cyrillic script (machine-made until reviewed).
    name_uz_cyrl: Mapped[str | None] = mapped_column(String(300))
    # When a native speaker checked all four names; empty = not reviewed yet.
    names_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    names_reviewed_by: Mapped[str | None] = mapped_column(String(100))
    # Any name edit, so search picks up the new names.
    names_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_leaf: Mapped[bool] = mapped_column(Boolean, default=True)
    tecdoc_generic_article_id: Mapped[str | None] = mapped_column(String(64))
    pcdb_part_type_id: Mapped[str | None] = mapped_column(String(64))

    parent: Mapped[Category | None] = relationship(remote_side="Category.id")
    attributes: Mapped[list[CategoryAttribute]] = relationship(
        back_populates="category",
        cascade="all, delete-orphan",
        order_by="CategoryAttribute.sort_order",
    )


class CategoryAttribute(Base):
    __tablename__ = "category_attributes"
    __table_args__ = (
        UniqueConstraint("category_id", "attribute_code", name="uq_category_attribute"),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    category_id: Mapped[str] = mapped_column(
        ForeignKey("categories.id", ondelete="CASCADE"), index=True
    )
    attribute_code: Mapped[str] = mapped_column(String(100))
    name_uz: Mapped[str] = mapped_column(String(300))
    name_ru: Mapped[str | None] = mapped_column(String(300))
    unit: Mapped[str | None] = mapped_column(String(50))
    data_type: Mapped[str] = mapped_column(String(30), default="TEXT")
    required: Mapped[bool] = mapped_column(Boolean, default=False)
    allowed_values: Mapped[str | None] = mapped_column(Text)
    is_filter: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int | None] = mapped_column(Integer)

    category: Mapped[Category] = relationship(back_populates="attributes")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(500), index=True)
    normalized_name: Mapped[str] = mapped_column(String(500), index=True)
    brand_id: Mapped[int | None] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"))
    category_id: Mapped[str | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), index=True
    )
    article_number: Mapped[str | None] = mapped_column(String(200), index=True)
    name_ru: Mapped[str | None] = mapped_column(String(500))
    name_en: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", index=True)
    unit: Mapped[str | None] = mapped_column(String(20))
    pack_qty: Mapped[int | None] = mapped_column(Integer)
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    length_mm: Mapped[Decimal | None] = mapped_column(Numeric(12, 1))
    width_mm: Mapped[Decimal | None] = mapped_column(Numeric(12, 1))
    height_mm: Mapped[Decimal | None] = mapped_column(Numeric(12, 1))
    ean: Mapped[str | None] = mapped_column(String(32))
    country_of_origin: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    universal: Mapped[bool] = mapped_column(Boolean, default=False)
    source_rows: Mapped[str | None] = mapped_column(Text)
    origin: Mapped[str | None] = mapped_column(String(100))
    position: Mapped[str | None] = mapped_column(String(50))
    side: Mapped[str | None] = mapped_column(String(50))
    engine_hint: Mapped[str | None] = mapped_column(String(100))
    merge_basis: Mapped[str | None] = mapped_column(String(50))
    audit_status: Mapped[str] = mapped_column(String(30), default="UNAUDITED", index=True)
    audit_reason: Mapped[str | None] = mapped_column(Text)
    is_searchable: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    search_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    brand: Mapped[Brand | None] = relationship(back_populates="products")
    category: Mapped[Category | None] = relationship()
    attributes: Mapped[list[ProductAttribute]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    reference_numbers: Mapped[list[ReferenceNumber]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    fitments: Mapped[list[Fitment]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    supplier_offers: Mapped[list[SupplierOffer]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    raw_supplier_products: Mapped[list[RawSupplierProduct]] = relationship(back_populates="product")


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    normalized_name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(50))
    telegram: Mapped[str | None] = mapped_column(String(100))
    address: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    source_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    supplier_type: Mapped[str | None] = mapped_column(String(50))
    city: Mapped[str | None] = mapped_column(String(200))
    contact: Mapped[str | None] = mapped_column(Text)
    default_currency: Mapped[str | None] = mapped_column(String(3))
    integration: Mapped[str | None] = mapped_column(String(50))
    update_frequency_days: Mapped[int | None] = mapped_column(Integer)
    default_lead_time_days: Mapped[int | None] = mapped_column(Integer)
    # Share of finished reservations the supplier honoured (0-100), over reliability_sample.
    reliability_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    reliability_sample: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # Business identity checked by the MegaParts team; shown to buyers as "verified seller".
    legal_name: Mapped[str | None] = mapped_column(String(300))
    inn: Mapped[str | None] = mapped_column(String(20))
    licence_number: Mapped[str | None] = mapped_column(String(100))
    work_hours: Mapped[str | None] = mapped_column(String(200))
    map_url: Mapped[str | None] = mapped_column(String(500))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The seller panel login (app/seller_auth.py), set up by staff. A new password from staff
    # must be replaced at the first login; raising session_version ends every open login.
    login: Mapped[str | None] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(300))
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, server_default=sa_false())
    session_version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    offers: Mapped[list[SupplierOffer]] = relationship(back_populates="supplier")
    raw_products: Mapped[list[RawSupplierProduct]] = relationship(back_populates="supplier")


class ReferenceNumber(Base):
    __tablename__ = "reference_numbers"
    __table_args__ = (
        UniqueConstraint("product_id", "normalized_number", "type", name="uq_product_reference"),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    number: Mapped[str] = mapped_column(String(200))
    normalized_number: Mapped[str] = mapped_column(String(200), index=True)
    type: Mapped[str] = mapped_column(String(50), index=True)
    source_supplier_id: Mapped[int | None] = mapped_column(
        ForeignKey("suppliers.id", ondelete="SET NULL")
    )
    source_id: Mapped[str | None] = mapped_column(String(64))
    number_brand_id: Mapped[int | None] = mapped_column(
        ForeignKey("brands.id", ondelete="SET NULL")
    )
    cross_source: Mapped[str | None] = mapped_column(String(50))
    confidence: Mapped[str | None] = mapped_column(String(20))
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verified_by: Mapped[str | None] = mapped_column(String(100))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)

    product: Mapped[Product] = relationship(back_populates="reference_numbers")
    source_supplier: Mapped[Supplier | None] = relationship()
    # Loaded with the numbers: part pages show each analog's brand.
    number_brand: Mapped[Brand | None] = relationship(lazy="selectin")

    @property
    def brand(self) -> str | None:
        """The maker of an analog: another brand's article for the same part. None for the
        part's own numbers and for carmaker numbers."""
        if self.number_brand_id is None or self.number_brand_id == self.product.brand_id:
            return None
        return self.number_brand.name if self.number_brand else None


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    make: Mapped[str | None] = mapped_column(String(150))
    model: Mapped[str] = mapped_column(String(300), index=True)
    generation: Mapped[str | None] = mapped_column(String(150))
    normalized_text: Mapped[str] = mapped_column(String(600), index=True)
    generation_code: Mapped[str | None] = mapped_column(String(100))
    modification: Mapped[str | None] = mapped_column(String(200))
    year_from: Mapped[int | None] = mapped_column(Integer)
    year_to: Mapped[int | None] = mapped_column(Integer)
    body_type: Mapped[str | None] = mapped_column(String(50))
    engine_code: Mapped[str | None] = mapped_column(String(100))
    displacement_cc: Mapped[int | None] = mapped_column(Integer)
    power_kw: Mapped[int | None] = mapped_column(Integer)
    fuel_type: Mapped[str | None] = mapped_column(String(50))
    transmission: Mapped[str | None] = mapped_column(String(50))
    drive_type: Mapped[str | None] = mapped_column(String(50))
    market: Mapped[str | None] = mapped_column(String(50))
    vin_wmi: Mapped[str | None] = mapped_column(String(20))
    vin_vds_pattern: Mapped[str | None] = mapped_column(String(50))
    tecdoc_ktype: Mapped[str | None] = mapped_column(String(64))
    vehicle_source: Mapped[str | None] = mapped_column(String(50))
    origin_type: Mapped[str | None] = mapped_column(String(50))
    plant: Mapped[str | None] = mapped_column(String(200))
    aliases: Mapped[str | None] = mapped_column(Text)
    parc_priority: Mapped[str | None] = mapped_column(String(20))
    data_confidence: Mapped[str | None] = mapped_column(String(20))
    notes: Mapped[str | None] = mapped_column(Text)

    fitments: Mapped[list[Fitment]] = relationship(back_populates="vehicle")


class Fitment(Base):
    __tablename__ = "fitments"
    __table_args__ = (
        UniqueConstraint(
            "product_id", "vehicle_id", "source_supplier_id", name="uq_product_vehicle_supplier"
        ),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    vehicle_id: Mapped[str] = mapped_column(
        ForeignKey("vehicles.id", ondelete="CASCADE"), index=True
    )
    source_vehicle_text: Mapped[str | None] = mapped_column(Text)
    source_supplier_id: Mapped[int | None] = mapped_column(
        ForeignKey("suppliers.id", ondelete="SET NULL")
    )
    source_id: Mapped[str | None] = mapped_column(String(64))
    position: Mapped[str | None] = mapped_column(String(30))
    side: Mapped[str | None] = mapped_column(String(30))
    vertical: Mapped[str | None] = mapped_column(String(30))
    qty_per_vehicle: Mapped[int | None] = mapped_column(Integer)
    year_from: Mapped[int | None] = mapped_column(Integer)
    year_to: Mapped[int | None] = mapped_column(Integer)
    vin_from: Mapped[str | None] = mapped_column(String(30))
    vin_to: Mapped[str | None] = mapped_column(String(30))
    condition_note: Mapped[str | None] = mapped_column(Text)
    fitment_source: Mapped[str | None] = mapped_column(String(50))
    confidence: Mapped[str | None] = mapped_column(String(20))
    verified: Mapped[bool] = mapped_column(Boolean, default=False)

    product: Mapped[Product] = relationship(back_populates="fitments")
    vehicle: Mapped[Vehicle] = relationship(back_populates="fitments")
    source_supplier: Mapped[Supplier | None] = relationship()


class SupplierOffer(Base):
    __tablename__ = "supplier_offers"
    __table_args__ = (
        UniqueConstraint("source_offer_id", name="uq_source_offer_id"),
        Index(
            "uq_active_supplier_product_sku",
            "supplier_id",
            "product_id",
            "normalized_supplier_sku",
            unique=True,
            postgresql_where=text("is_active AND normalized_supplier_sku IS NOT NULL"),
            sqlite_where=text("is_active = 1 AND normalized_supplier_sku IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    source_offer_id: Mapped[str] = mapped_column(String(64))
    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE"), index=True
    )
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    supplier_sku: Mapped[str | None] = mapped_column(String(200))
    normalized_supplier_sku: Mapped[str | None] = mapped_column(String(200), index=True)
    price: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="UZS")
    stock_qty: Mapped[int | None] = mapped_column(Integer)
    warehouse: Mapped[str | None] = mapped_column(String(200))
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_type: Mapped[str] = mapped_column(String(20), default="EXCEL")
    source_reference: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    data_status: Mapped[str] = mapped_column(String(50), default="DEMO")
    price_type: Mapped[str | None] = mapped_column(String(30))
    lead_time_days: Mapped[int | None] = mapped_column(Integer)
    min_order_qty: Mapped[int | None] = mapped_column(Integer)
    condition: Mapped[str | None] = mapped_column(String(30))
    source_data_status: Mapped[str | None] = mapped_column(String(30))
    # GENUINE (carmaker part), OE (original-equipment maker's brand), AFTERMARKET or BUDGET.
    part_origin: Mapped[str | None] = mapped_column(String(20))
    warranty_months: Mapped[int | None] = mapped_column(Integer)
    warranty_km: Mapped[int | None] = mapped_column(Integer)
    return_days: Mapped[int | None] = mapped_column(Integer)
    # The seller's own label: NEW_ARRIVAL, DISCOUNT (with discount_percent), PRICE_DROP or
    # NEW_PRICE, as their price list marks it ("YANGI KELDI", "-20% AKSIYA").
    promo: Mapped[str | None] = mapped_column(String(30))
    discount_percent: Mapped[int | None] = mapped_column(Integer)
    # Pieces per carton in the seller's list ("KAROBKA").
    pack_qty: Mapped[int | None] = mapped_column(Integer)

    supplier: Mapped[Supplier] = relationship(back_populates="offers")
    product: Mapped[Product] = relationship(back_populates="supplier_offers")


class RawSupplierProduct(Base):
    __tablename__ = "raw_supplier_products"
    __table_args__ = (UniqueConstraint("source_raw_id", name="uq_source_raw_id"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    source_raw_id: Mapped[str] = mapped_column(String(64))
    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE"), index=True
    )
    source_row: Mapped[int | None] = mapped_column(Integer)
    product_id: Mapped[str | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), index=True
    )
    raw_name: Mapped[str] = mapped_column(Text)
    parsed_product_name: Mapped[str | None] = mapped_column(Text)
    raw_brand: Mapped[str | None] = mapped_column(String(200))
    supplier_code: Mapped[str | None] = mapped_column(String(200))
    supplier_code_type: Mapped[str | None] = mapped_column(String(50))
    origin: Mapped[str | None] = mapped_column(String(100))
    unit: Mapped[str | None] = mapped_column(String(50))
    vehicle_raw: Mapped[str | None] = mapped_column(Text)
    position: Mapped[str | None] = mapped_column(String(50))
    side: Mapped[str | None] = mapped_column(String(50))
    engine_hint: Mapped[str | None] = mapped_column(String(100))
    audit_status: Mapped[str] = mapped_column(String(30), default="UNAUDITED", index=True)
    audit_reason: Mapped[str | None] = mapped_column(Text)
    source_payload: Mapped[dict] = mapped_column(JSON, default=dict)

    supplier: Mapped[Supplier] = relationship(back_populates="raw_products")
    product: Mapped[Product | None] = relationship(back_populates="raw_supplier_products")


class SearchEvent(Base):
    __tablename__ = "search_events"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id: Mapped[str | None] = mapped_column(String(100), index=True)
    session_id: Mapped[str] = mapped_column(String(100), index=True)
    query_raw: Mapped[str] = mapped_column(String(500))
    query_normalized: Mapped[str] = mapped_column(String(500), index=True)
    result_count: Mapped[int] = mapped_column(Integer)
    search_time_ms: Mapped[float] = mapped_column(Numeric(12, 3))
    top_product_ids: Mapped[list[str]] = mapped_column(JSON, default=list)
    clicked_product_id: Mapped[str | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), index=True
    )
    clicked_supplier_id: Mapped[int | None] = mapped_column(
        ForeignKey("suppliers.id", ondelete="SET NULL"), index=True
    )
    action: Mapped[str | None] = mapped_column(String(30), index=True, default="search")
    detected_vehicle: Mapped[str | None] = mapped_column(String(200), index=True)
    detected_product_terms: Mapped[list[str]] = mapped_column(JSON, default=list)
    detected_reference: Mapped[str | None] = mapped_column(String(200), index=True)
    detected_brand: Mapped[str | None] = mapped_column(String(200), index=True)
    detected_position: Mapped[str | None] = mapped_column(String(50), index=True)
    detected_side: Mapped[str | None] = mapped_column(String(50), index=True)
    result_group_distribution: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)
    top_result_score: Mapped[float | None] = mapped_column(Numeric(12, 3))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    clicked_product: Mapped[Product | None] = relationship()
    clicked_supplier: Mapped[Supplier | None] = relationship()
    feedback: Mapped[PilotFeedback | None] = relationship(
        back_populates="search_event", cascade="all, delete-orphan", uselist=False
    )


class PilotFeedback(Base):
    __tablename__ = "pilot_feedback"
    __table_args__ = (
        CheckConstraint(
            "user_rating IS NULL OR (user_rating >= 1 AND user_rating <= 5)",
            name="ck_pilot_feedback_rating",
        ),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    search_event_id: Mapped[int] = mapped_column(
        ForeignKey("search_events.id", ondelete="CASCADE"), unique=True, index=True
    )
    found_correct_part: Mapped[bool] = mapped_column(Boolean)
    correct_in_top_3: Mapped[bool] = mapped_column(Boolean)
    user_rating: Mapped[int | None] = mapped_column(Integer)
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    search_event: Mapped[SearchEvent] = relationship(back_populates="feedback")


class SupplierProductMapping(Base):
    __tablename__ = "supplier_product_mappings"
    __table_args__ = (
        UniqueConstraint("supplier_id", "normalized_supplier_sku", name="uq_supplier_sku_mapping"),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE"), index=True
    )
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    supplier_sku: Mapped[str] = mapped_column(String(200))
    normalized_supplier_sku: Mapped[str] = mapped_column(String(200))
    mapping_type: Mapped[str] = mapped_column(String(30), default="CONFIRMED")
    is_confirmed: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    supplier: Mapped[Supplier] = relationship()
    product: Mapped[Product] = relationship()


class SupplierImport(Base):
    __tablename__ = "supplier_imports"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE"), index=True
    )
    source_filename: Mapped[str | None] = mapped_column(String(500))
    source_type: Mapped[str] = mapped_column(String(20), default="EXCEL")
    rows_received: Mapped[int] = mapped_column(Integer, default=0)
    rows_matched: Mapped[int] = mapped_column(Integer, default=0)
    unmatched_rows: Mapped[int] = mapped_column(Integer, default=0)
    updated_offers: Mapped[int] = mapped_column(Integer, default=0)
    new_offers: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="PROCESSING")
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    supplier: Mapped[Supplier] = relationship()


class OfferImportReview(Base):
    __tablename__ = "offer_import_review"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    import_id: Mapped[int] = mapped_column(
        ForeignKey("supplier_imports.id", ondelete="CASCADE"), index=True
    )
    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE"), index=True
    )
    supplier_sku: Mapped[str | None] = mapped_column(String(200))
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    suggested_product_id: Mapped[str | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(30), default="PENDING", index=True)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    supplier_import: Mapped[SupplierImport] = relationship()
    supplier: Mapped[Supplier] = relationship()
    suggested_product: Mapped[Product | None] = relationship()


class ReservationRequest(Base):
    __tablename__ = "reservation_requests"
    __table_args__ = (CheckConstraint("quantity > 0", name="ck_reservation_quantity_positive"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id: Mapped[str | None] = mapped_column(String(100), index=True)
    session_id: Mapped[str] = mapped_column(String(100), index=True)
    search_event_id: Mapped[int | None] = mapped_column(
        ForeignKey("search_events.id", ondelete="SET NULL"), index=True
    )
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    supplier_offer_id: Mapped[int] = mapped_column(
        ForeignKey("supplier_offers.id", ondelete="CASCADE"), index=True
    )
    quantity: Mapped[int] = mapped_column(Integer)
    # The price when the buyer sent it: the seller may change the offer's price later.
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    currency: Mapped[str | None] = mapped_column(String(3))
    phone: Mapped[str | None] = mapped_column(String(50))
    # REQUESTED -> CONFIRMED -> READY -> COMPLETED, or CANCELLED at any point.
    status: Mapped[str] = mapped_column(String(30), default="REQUESTED", index=True)
    # How it ended, for supplier reliability: HONOURED, WRONG_FIT, OUT_OF_STOCK,
    # PRICE_CHANGED or NO_SHOW (the buyer's doing, so it does not count against the supplier).
    outcome: Mapped[str | None] = mapped_column(String(30), index=True)
    # The buyer's car and VIN go to the supplier so fit can be checked before pickup.
    vehicle_id: Mapped[str | None] = mapped_column(
        ForeignKey("vehicles.id", ondelete="SET NULL"), index=True
    )
    vehicle_label: Mapped[str | None] = mapped_column(String(300))
    vin: Mapped[str | None] = mapped_column(String(17))
    note: Mapped[str | None] = mapped_column(Text)
    # Reservations sent together from one basket share this id, one per seller and part.
    basket_id: Mapped[str | None] = mapped_column(String(40), index=True)
    # The seller's part of an order this reservation belongs to (app/fulfillment.py).
    fulfillment_group_id: Mapped[int | None] = mapped_column(
        ForeignKey("fulfillment_groups.id", ondelete="SET NULL"), index=True
    )
    # The buyer's account, when they were logged in (or logged in later on this browser).
    customer_id: Mapped[int | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    product: Mapped[Product] = relationship()
    supplier_offer: Mapped[SupplierOffer] = relationship()
    search_event: Mapped[SearchEvent | None] = relationship()


class SellerApplication(Base):
    """A shop that wants to sell on MegaParts, from the "Sell on MegaParts" page."""

    __tablename__ = "seller_applications"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    business_name: Mapped[str] = mapped_column(String(200))
    contact_name: Mapped[str | None] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(50))
    telegram: Mapped[str | None] = mapped_column(String(100))
    city: Mapped[str | None] = mapped_column(String(200))
    address: Mapped[str | None] = mapped_column(Text)
    cars: Mapped[str | None] = mapped_column(String(300))
    note: Mapped[str | None] = mapped_column(Text)
    # NEW -> CONTACTED -> ONBOARDED, or DECLINED.
    status: Mapped[str] = mapped_column(String(20), default="NEW", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class PartRequest(Base):
    """A part the buyer could not find, passed to suppliers instead of a dead end."""

    __tablename__ = "part_requests"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(100), index=True)
    query: Mapped[str] = mapped_column(String(300))
    vehicle_id: Mapped[str | None] = mapped_column(ForeignKey("vehicles.id", ondelete="SET NULL"))
    vehicle_label: Mapped[str | None] = mapped_column(String(300))
    vin: Mapped[str | None] = mapped_column(String(17))
    contact: Mapped[str] = mapped_column(String(200))
    note: Mapped[str | None] = mapped_column(Text)
    # OPEN -> ANSWERED -> CLOSED
    status: Mapped[str] = mapped_column(String(20), default="OPEN", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class OemSuggestion(Base):
    """An OEM code a buyer or mechanic sent for a part; staff check it before it is shown."""

    __tablename__ = "oem_suggestions"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(100), index=True)
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    number: Mapped[str] = mapped_column(String(200))
    normalized_number: Mapped[str] = mapped_column(String(200), index=True)
    # Why the code was offered, for a code from a file ("matched by car model; other codes…").
    note: Mapped[str | None] = mapped_column(Text)
    # NEW -> ACCEPTED (added to the part as an OEM code) or REJECTED.
    status: Mapped[str] = mapped_column(String(20), default="NEW", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    product: Mapped[Product] = relationship()


class ManufacturerCode(Base):
    """A VIN's first three characters (WMI): who made the car and where (app/vin.py)."""

    __tablename__ = "wmi"

    # 3 characters, or 6 for small makers (a code ending in 9 plus VIN positions 12–14).
    code: Mapped[str] = mapped_column(String(6), primary_key=True)
    make: Mapped[str | None] = mapped_column(String(120))
    manufacturer: Mapped[str | None] = mapped_column(String(200))
    country: Mapped[str | None] = mapped_column(String(2))
    vehicle_type: Mapped[str | None] = mapped_column(String(120))
    # VPIC (NHTSA's list) or MANUAL (codes vPIC lacks, to confirm against real VINs).
    source: Mapped[str] = mapped_column(String(20), default="VPIC")
    note: Mapped[str | None] = mapped_column(Text)


class VinLookup(Base):
    """Every VIN a customer entered, valid or not: what people mistype, which makers we lack."""

    __tablename__ = "vin_lookups"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    session_id: Mapped[str | None] = mapped_column(String(100), index=True)
    # Where it was typed: car, reservation, basket, request.
    source: Mapped[str | None] = mapped_column(String(30))
    raw_input: Mapped[str] = mapped_column(String(60))
    vin: Mapped[str | None] = mapped_column(String(17), index=True)
    valid: Mapped[bool] = mapped_column(Boolean, index=True)
    # EMPTY, LENGTH, CHARACTERS or CHECK_DIGIT when not valid.
    problem: Mapped[str | None] = mapped_column(String(20))
    check_digit: Mapped[str | None] = mapped_column(String(10))
    wmi: Mapped[str | None] = mapped_column(String(6), index=True)
    make: Mapped[str | None] = mapped_column(String(120))
    country: Mapped[str | None] = mapped_column(String(2))
    model_year: Mapped[int | None] = mapped_column(Integer)
    # Layer 2: how the car was found (CACHE, VPIC, PATTERN or NONE) and its model.
    decoded_by: Mapped[str | None] = mapped_column(String(20), index=True)
    model: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class VinCar(Base):
    """The car behind one VIN, kept for good (the plan's vin_cache): what vPIC said, what the
    customer told us and, later, what a paid lookup returned (app/vin_cars.py)."""

    __tablename__ = "vin_cache"

    vin: Mapped[str] = mapped_column(String(17), primary_key=True)
    # VPIC, CUSTOMER, PAID: who gave the model below. Empty while no source knows it.
    source: Mapped[str | None] = mapped_column(String(20))
    make: Mapped[str | None] = mapped_column(String(120))
    model: Mapped[str | None] = mapped_column(String(200))
    model_year: Mapped[int | None] = mapped_column(Integer)
    trim: Mapped[str | None] = mapped_column(String(200))
    body: Mapped[str | None] = mapped_column(String(30))
    engine_l: Mapped[Decimal | None] = mapped_column(Numeric(4, 1))
    cylinders: Mapped[int | None] = mapped_column(Integer)
    fuel: Mapped[str | None] = mapped_column(String(30))
    drive: Mapped[str | None] = mapped_column(String(30))
    transmission: Mapped[str | None] = mapped_column(String(30))
    plant_country: Mapped[str | None] = mapped_column(String(2))
    vehicle_id: Mapped[str | None] = mapped_column(ForeignKey("vehicles.id", ondelete="SET NULL"))
    # vPIC was asked once; its answer is kept even when it knew only the make.
    vpic_checked: Mapped[bool] = mapped_column(Boolean, default=False)
    vpic_raw: Mapped[dict | None] = mapped_column(JSON)
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class VdsPattern(Base):
    """VIN positions 1–8 plus 10 → model and engine, learned from customers and paid lookups.
    One source is LIKELY, two or more agreeing are CONFIRMED."""

    __tablename__ = "vds_patterns"
    __table_args__ = (UniqueConstraint("key", "make", "model", name="uq_vds_patterns_key_car"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(9), index=True)
    make: Mapped[str] = mapped_column(String(120))
    model: Mapped[str] = mapped_column(String(200))
    trim: Mapped[str | None] = mapped_column(String(200))
    body: Mapped[str | None] = mapped_column(String(30))
    engine_l: Mapped[Decimal | None] = mapped_column(Numeric(4, 1))
    fuel: Mapped[str | None] = mapped_column(String(30))
    year_from: Mapped[int | None] = mapped_column(Integer)
    year_to: Mapped[int | None] = mapped_column(Integer)
    vehicle_id: Mapped[str | None] = mapped_column(ForeignKey("vehicles.id", ondelete="SET NULL"))
    votes: Mapped[int] = mapped_column(Integer, default=0)
    # Where the votes came from: CUSTOMER, MANUAL, PAID, FILE (a VIN list, app/data/vds_seed.csv).
    sources: Mapped[str | None] = mapped_column(String(100))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class VinFeedback(Base):
    """A customer's answer to "Is this your car?", and the car they chose when it was not."""

    __tablename__ = "vin_feedback"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    vin: Mapped[str] = mapped_column(String(17), index=True)
    pattern_key: Mapped[str] = mapped_column(String(9), index=True)
    session_id: Mapped[str | None] = mapped_column(String(100), index=True)
    # What the site showed: its source (VPIC, PATTERN, CUSTOMER or NONE) and the car.
    shown_source: Mapped[str | None] = mapped_column(String(20))
    shown_car: Mapped[str | None] = mapped_column(String(300))
    correct: Mapped[bool | None] = mapped_column(Boolean)
    make: Mapped[str | None] = mapped_column(String(120))
    model: Mapped[str | None] = mapped_column(String(200))
    model_year: Mapped[int | None] = mapped_column(Integer)
    vehicle_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class VinBuild(Base):
    """The exact build of one VIN from the paid provider (17vin), kept for good so each car is
    paid for once (layer 3, app/vin_paid.py). A VIN the provider doesn't know is kept too, and
    asked again only after a month."""

    __tablename__ = "vin_builds"

    vin: Mapped[str] = mapped_column(String(17), primary_key=True)
    provider: Mapped[str] = mapped_column(String(20), default="17VIN")
    # FOUND, NO_DATA (the provider has nothing on this VIN) or UNSUPPORTED (nor on its brand).
    status: Mapped[str] = mapped_column(String(20), index=True)
    exact: Mapped[bool] = mapped_column(Boolean, default=False)
    # The provider's catalogue for this car; layer 4 asks for parts with it.
    epc: Mapped[str | None] = mapped_column(String(60))
    epc_id: Mapped[str | None] = mapped_column(String(60))
    make: Mapped[str | None] = mapped_column(String(120))
    model: Mapped[str | None] = mapped_column(String(200))
    model_year: Mapped[int | None] = mapped_column(Integer)
    trim: Mapped[str | None] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(500))
    body: Mapped[str | None] = mapped_column(String(30))
    engine_code: Mapped[str | None] = mapped_column(String(60))
    engine_l: Mapped[Decimal | None] = mapped_column(Numeric(4, 1))
    fuel: Mapped[str | None] = mapped_column(String(30))
    drive: Mapped[str | None] = mapped_column(String(30))
    transmission: Mapped[str | None] = mapped_column(String(30))
    transmission_text: Mapped[str | None] = mapped_column(String(200))
    transmission_code: Mapped[str | None] = mapped_column(String(60))
    chassis_code: Mapped[str | None] = mapped_column(String(60))
    model_code: Mapped[str | None] = mapped_column(String(100))
    # YYYYMM, for the brands that give it.
    build_date: Mapped[str | None] = mapped_column(String(8))
    # The maker's own option list: [{"name", "value", "major"}].
    options: Mapped[list | None] = mapped_column(JSON)
    raw: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class VinPaidCall(Base):
    """Every call to the paid provider: what it cost, and the daily limits."""

    __tablename__ = "vin_paid_calls"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    vin: Mapped[str | None] = mapped_column(String(17), index=True)
    session_id: Mapped[str | None] = mapped_column(String(100), index=True)
    provider: Mapped[str] = mapped_column(String(20), default="17VIN")
    # The provider's API number: 3001 is the VIN decoder.
    endpoint: Mapped[str] = mapped_column(String(10))
    # The provider's status code; empty when it couldn't be reached.
    code: Mapped[int | None] = mapped_column(Integer)
    # FOUND, NO_DATA, UNSUPPORTED, ACCOUNT (login or balance problem), ERROR, OFFLINE.
    status: Mapped[str] = mapped_column(String(20), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class CrossRef(Base):
    """A link between two part numbers (layer 5, app/crossref.py). Brand and number go together:
    the same number can be two different parts at two brands. An empty brand (most carmaker
    numbers) matches any brand.

    Holds links from staff, uploaded cross lists and (later) 17vin, and staff decisions on two
    numbers a seller listed on one part (source SELLER): VERIFIED makes them a link, REJECTED
    stops them being suggested again."""

    __tablename__ = "cross_refs"
    __table_args__ = (
        UniqueConstraint(
            "norm_a", "brand_a_key", "norm_b", "brand_b_key", "link_type", name="uq_cross_refs_link"
        ),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    brand_a: Mapped[str | None] = mapped_column(String(120))
    brand_a_key: Mapped[str] = mapped_column(String(120), default="")
    number_a: Mapped[str] = mapped_column(String(200))
    norm_a: Mapped[str] = mapped_column(String(200), index=True)
    brand_b: Mapped[str | None] = mapped_column(String(120))
    brand_b_key: Mapped[str] = mapped_column(String(120), default="")
    number_b: Mapped[str] = mapped_column(String(200))
    norm_b: Mapped[str] = mapped_column(String(200), index=True)
    # EQUIVALENT (same part, both ways) or REPLACEMENT (a is replaced by the newer b).
    link_type: Mapped[str] = mapped_column(String(20))
    # SELLER, FILE (an uploaded cross list), MANUAL, SUPERSESSION; later 17VIN, TECDOC.
    source: Mapped[str] = mapped_column(String(20))
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id", ondelete="SET NULL"))
    # ACTIVE, VERIFIED (staff checked it) or REJECTED (never followed).
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", index=True)
    note: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MatchCheck(Base):
    """Staff checked one match: does this number lead to this part? A WRONG one is not shown
    again (layer 5's spot checks)."""

    __tablename__ = "cross_ref_checks"
    __table_args__ = (UniqueConstraint("norm", "product_id", name="uq_cross_ref_checks_match"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    number: Mapped[str] = mapped_column(String(200))
    norm: Mapped[str] = mapped_column(String(200), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    # ORIGINAL, NEWER or EQUIVALENT, and how many links led there, as shown when checked.
    kind: Mapped[str | None] = mapped_column(String(20))
    links: Mapped[int] = mapped_column(Integer, default=0)
    verdict: Mapped[str] = mapped_column(String(10))
    checked_by: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FitReport(Base):
    """A buyer saying whether a part fitted their car, to catch wrong fitment data."""

    __tablename__ = "fit_reports"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(100), index=True)
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    vehicle_id: Mapped[str | None] = mapped_column(
        ForeignKey("vehicles.id", ondelete="SET NULL"), index=True
    )
    vehicle_label: Mapped[str | None] = mapped_column(String(300))
    fits: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class SearchEventAction(Base):
    __tablename__ = "search_event_actions"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    search_event_id: Mapped[int] = mapped_column(
        ForeignKey("search_events.id", ondelete="CASCADE"), index=True
    )
    action: Mapped[str] = mapped_column(String(40), index=True)
    product_id: Mapped[str | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), index=True
    )
    supplier_id: Mapped[int | None] = mapped_column(
        ForeignKey("suppliers.id", ondelete="SET NULL"), index=True
    )
    supplier_offer_id: Mapped[int | None] = mapped_column(
        ForeignKey("supplier_offers.id", ondelete="SET NULL"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    search_event: Mapped[SearchEvent] = relationship()


Index("ix_products_name_brand", Product.normalized_name, Product.brand_id)
Index("ix_products_searchable_status", Product.is_searchable, Product.audit_status)


class SearchAlias(Base):
    """Admin-curated search vocabulary layered over app.search_vocabulary."""

    __tablename__ = "search_aliases"
    __table_args__ = (
        UniqueConstraint("kind", "alias", name="uq_search_alias_kind_alias"),
        CheckConstraint("kind IN ('product', 'vehicle')", name="ck_search_alias_kind"),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(20), index=True)
    alias: Mapped[str] = mapped_column(String(200))
    canonical: Mapped[str] = mapped_column(String(200))
    source_query: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class ProductAttribute(Base):
    __tablename__ = "product_attributes"
    __table_args__ = (
        UniqueConstraint("product_id", "attribute_code", name="uq_product_attribute"),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    attribute_code: Mapped[str] = mapped_column(String(100))
    value: Mapped[str] = mapped_column(Text)
    unit: Mapped[str | None] = mapped_column(String(50))
    source: Mapped[str | None] = mapped_column(String(50))

    product: Mapped[Product] = relationship(back_populates="attributes")


class SearchSynonym(Base):
    """Workbook "Search Synonyms": alternative names (translit, official) for catalog targets."""

    __tablename__ = "search_synonyms"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    target_type: Mapped[str] = mapped_column(String(30), index=True)
    target_id: Mapped[str] = mapped_column(String(64), index=True)
    term: Mapped[str] = mapped_column(String(300))
    lang: Mapped[str | None] = mapped_column(String(10))
    synonym_type: Mapped[str | None] = mapped_column(String(30))


class Supersession(Base):
    __tablename__ = "supersessions"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    old_number_raw: Mapped[str] = mapped_column(String(200))
    old_brand_id: Mapped[int | None] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"))
    old_product_id: Mapped[str | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL")
    )
    new_product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    interchangeability: Mapped[str | None] = mapped_column(String(30))
    effective_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)


class KitComponent(Base):
    __tablename__ = "kit_components"
    __table_args__ = (
        UniqueConstraint("kit_product_id", "component_product_id", name="uq_kit_component"),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    kit_product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    component_product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    qty: Mapped[int] = mapped_column(Integer, default=1)
    notes: Mapped[str | None] = mapped_column(Text)


class ProductMedia(Base):
    __tablename__ = "product_media"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    media_type: Mapped[str] = mapped_column(String(30))
    url_or_path: Mapped[str] = mapped_column(Text)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    source: Mapped[str | None] = mapped_column(String(100))
    license_note: Mapped[str | None] = mapped_column(Text)


class CatalogReviewItem(Base):
    """Workbook "Review Queue": raw rows a person still has to confirm."""

    __tablename__ = "catalog_review_items"

    raw_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    supplier: Mapped[str | None] = mapped_column(String(200))
    product_id: Mapped[str | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), index=True
    )
    raw_name: Mapped[str | None] = mapped_column(Text)
    parsed_product_name: Mapped[str | None] = mapped_column(Text)
    brand: Mapped[str | None] = mapped_column(String(200))
    reference: Mapped[str | None] = mapped_column(String(200))
    vehicle_raw: Mapped[str | None] = mapped_column(Text)
    review_reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), index=True)
    reviewer: Mapped[str | None] = mapped_column(String(100))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_note: Mapped[str | None] = mapped_column(Text)


class ProductAudit(Base):
    """Workbook "Cross Supplier Audit" (its CONFLICT rows are the "Merge Conflicts" sheet).

    A product can have several findings, e.g. analog-group and duplicate checks.
    """

    __tablename__ = "product_audits"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    brand: Mapped[str | None] = mapped_column(String(300))
    reference: Mapped[str | None] = mapped_column(String(300))
    master_name: Mapped[str | None] = mapped_column(Text)
    supplier_count: Mapped[int | None] = mapped_column(Integer)
    suppliers: Mapped[str | None] = mapped_column(Text)
    cross_name_similarity: Mapped[str | None] = mapped_column(String(30))
    internal_collision: Mapped[str | None] = mapped_column(String(10))
    positions: Mapped[str | None] = mapped_column(Text)
    sides: Mapped[str | None] = mapped_column(Text)
    merge_status: Mapped[str] = mapped_column(String(30), index=True)
    audit_reason: Mapped[str | None] = mapped_column(Text)
    source_rows: Mapped[str | None] = mapped_column(Text)
    attr_conflict: Mapped[str | None] = mapped_column(Text)


class CatalogSetting(Base):
    __tablename__ = "catalog_settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str | None] = mapped_column(Text)
    note: Mapped[str | None] = mapped_column(Text)


class CatalogListValue(Base):
    """Workbook "Lists": allowed values that drive the catalog form dropdowns."""

    __tablename__ = "catalog_list_values"
    __table_args__ = (UniqueConstraint("list_name", "value", name="uq_catalog_list_value"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    list_name: Mapped[str] = mapped_column(String(100), index=True)
    value: Mapped[str] = mapped_column(String(200))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class CatalogFieldDoc(Base):
    """Workbook "Data Dictionary": per-column help text shown in the catalog forms."""

    __tablename__ = "catalog_field_docs"

    sheet: Mapped[str] = mapped_column(String(100), primary_key=True)
    column: Mapped[str] = mapped_column(String(100), primary_key=True)
    required: Mapped[bool] = mapped_column(Boolean, default=False)
    kind: Mapped[str | None] = mapped_column(String(50))
    allowed_values: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)


class OemReferencePart(Base):
    """A part from a parts catalogue file (app/oem_reference.py): another maker's part, the
    carmaker OE codes it replaces and the cars it fits. Private: it checks sellers' OEM codes,
    and only parts whose code it confirms get its cars and analog numbers on the site."""

    __tablename__ = "oem_reference_parts"

    # The file's own part id.
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    # The file's part type ("Brake pad set"); app.oem_reference reads our category from it.
    part_type: Mapped[str] = mapped_column(String(200))
    brand: Mapped[str] = mapped_column(String(120))
    article: Mapped[str] = mapped_column(String(120))
    # Our cars it fits, as "make|model|generation" keys (app.oem_reference.ENGINE_CARS).
    cars: Mapped[list] = mapped_column(JSON, default=list)
    source: Mapped[str | None] = mapped_column(String(300))

    codes: Mapped[list[OemReferenceCode]] = relationship(
        back_populates="part", cascade="all, delete-orphan"
    )


class OemReferenceCode(Base):
    """One carmaker OE code a catalogue file lists for a part."""

    __tablename__ = "oem_reference_codes"

    normalized_code: Mapped[str] = mapped_column(String(60), primary_key=True)
    part_id: Mapped[str] = mapped_column(
        ForeignKey("oem_reference_parts.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    code: Mapped[str] = mapped_column(String(60))

    part: Mapped[OemReferencePart] = relationship(back_populates="codes")


# ---------- Delivery and self-pickup (app/fulfillment.py) ----------


class PickupLocation(Base):
    """A place where a seller hands over parts; a seller may have several warehouses."""

    __tablename__ = "pickup_locations"
    __table_args__ = (
        CheckConstraint("latitude IS NULL OR (latitude BETWEEN -90 AND 90)", name="ck_pickup_latitude"),
        CheckConstraint(
            "longitude IS NULL OR (longitude BETWEEN -180 AND 180)", name="ck_pickup_longitude"
        ),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    address: Mapped[str] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(200))
    district: Mapped[str | None] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(50))
    work_hours: Mapped[str | None] = mapped_column(String(200))
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    map_url: Mapped[str | None] = mapped_column(String(500))
    instructions: Mapped[str | None] = mapped_column(Text)
    # Offered first when a seller has several places.
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    supplier: Mapped[Supplier] = relationship()


class DeliverySettings(Base):
    """One row: the delivery fee and when couriers can come."""

    __tablename__ = "delivery_settings"
    __table_args__ = (
        CheckConstraint("fee >= 0", name="ck_delivery_fee"),
        CheckConstraint("min_prep_hours >= 0", name="ck_delivery_prep"),
        CheckConstraint("days_ahead BETWEEN 1 AND 60", name="ck_delivery_days_ahead"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    fee: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    currency: Mapped[str] = mapped_column(String(3), default="UZS")
    # Hours sellers need to get a part ready before a courier can take it.
    min_prep_hours: Mapped[int] = mapped_column(Integer, default=24)
    days_ahead: Mapped[int] = mapped_column(Integer, default=14)
    # ISO weekdays couriers work: "123456" is Monday to Saturday.
    weekdays: Mapped[str] = mapped_column(String(7), default="123456")
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DeliveryTimeSlot(Base):
    __tablename__ = "delivery_time_slots"
    __table_args__ = (CheckConstraint("start_time < end_time", name="ck_delivery_slot_order"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    start_time: Mapped[str] = mapped_column(String(5))  # "10:00"
    end_time: Mapped[str] = mapped_column(String(5))
    weekdays: Mapped[str] = mapped_column(String(7), default="1234567")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class DeliveryClosedDate(Base):
    """A holiday or any day couriers do not come."""

    __tablename__ = "delivery_closed_dates"

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    reason: Mapped[str | None] = mapped_column(String(200))


class CustomerOrder(Base):
    """A basket the buyer sent, with how each seller's part reaches them."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    number: Mapped[str | None] = mapped_column(String(20), unique=True)
    session_id: Mapped[str] = mapped_column(String(100), index=True)
    basket_id: Mapped[str] = mapped_column(String(40), unique=True)
    customer_id: Mapped[int | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), index=True
    )
    customer_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(50))
    # OPEN until every seller's part is delivered, collected or cancelled.
    status: Mapped[str] = mapped_column(String(20), default="OPEN", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    groups: Mapped[list[FulfillmentGroup]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="FulfillmentGroup.id"
    )
    address: Mapped[DeliveryAddress | None] = relationship(
        back_populates="order", cascade="all, delete-orphan", uselist=False
    )


class DeliveryAddress(Base):
    __tablename__ = "delivery_addresses"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), unique=True)
    region: Mapped[str] = mapped_column(String(100))
    district: Mapped[str] = mapped_column(String(150))
    street: Mapped[str] = mapped_column(String(300))
    building: Mapped[str] = mapped_column(String(50))
    apartment: Mapped[str | None] = mapped_column(String(50))
    details: Mapped[str | None] = mapped_column(Text)  # landmark, entrance, floor
    courier_note: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    order: Mapped[CustomerOrder] = relationship(back_populates="address")


class FulfillmentGroup(Base):
    """One seller's part of an order: delivered by courier or collected by the buyer, with its
    own status, so one seller can be ready while another is still preparing."""

    __tablename__ = "fulfillment_groups"
    __table_args__ = (
        UniqueConstraint("order_id", "supplier_id", name="uq_group_order_supplier"),
        CheckConstraint("method IN ('DELIVERY', 'PICKUP')", name="ck_group_method"),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True)
    method: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(30), index=True)
    pickup_location_id: Mapped[int | None] = mapped_column(
        ForeignKey("pickup_locations.id", ondelete="SET NULL"), index=True
    )
    # The buyer's wish; a courier service confirms its own date on the delivery.
    preferred_date: Mapped[date | None] = mapped_column(Date)
    time_slot_id: Mapped[int | None] = mapped_column(
        ForeignKey("delivery_time_slots.id", ondelete="SET NULL")
    )
    time_slot_label: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    order: Mapped[CustomerOrder] = relationship(back_populates="groups")
    supplier: Mapped[Supplier] = relationship()
    pickup_location: Mapped[PickupLocation | None] = relationship()
    delivery: Mapped[Delivery | None] = relationship(
        back_populates="group", cascade="all, delete-orphan", uselist=False
    )
    history: Mapped[list[FulfillmentStatusEvent]] = relationship(
        back_populates="group", cascade="all, delete-orphan",
        order_by="FulfillmentStatusEvent.id",
    )
    items: Mapped[list[ReservationRequest]] = relationship(order_by="ReservationRequest.id")


class Delivery(Base):
    """A courier request for one seller's part, as the delivery provider knows it."""

    __tablename__ = "deliveries"
    __table_args__ = (UniqueConstraint("provider", "external_id", name="uq_delivery_external"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    group_id: Mapped[int] = mapped_column(
        ForeignKey("fulfillment_groups.id", ondelete="CASCADE"), unique=True
    )
    provider: Mapped[str] = mapped_column(String(30))
    external_id: Mapped[str | None] = mapped_column(String(100))
    tracking_number: Mapped[str | None] = mapped_column(String(100), index=True)
    fee: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    currency: Mapped[str | None] = mapped_column(String(3))
    # Set only when the provider confirms; until then the group's preferred date is a wish.
    confirmed_date: Mapped[date | None] = mapped_column(Date)
    confirmed_slot: Mapped[str | None] = mapped_column(String(40))
    last_error: Mapped[str | None] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    group: Mapped[FulfillmentGroup] = relationship(back_populates="delivery")


class FulfillmentStatusEvent(Base):
    __tablename__ = "fulfillment_status_history"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    group_id: Mapped[int] = mapped_column(
        ForeignKey("fulfillment_groups.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str] = mapped_column(String(30))
    # BUYER, STAFF, SELLER, PROVIDER or SYSTEM.
    actor: Mapped[str] = mapped_column(String(20))
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    group: Mapped[FulfillmentGroup] = relationship(back_populates="history")


class DeliveryWebhookEvent(Base):
    """Every call a delivery provider made to us, kept as received."""

    __tablename__ = "delivery_webhook_events"
    __table_args__ = (UniqueConstraint("provider", "event_id", name="uq_webhook_event"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(30))
    event_id: Mapped[str | None] = mapped_column(String(150))
    signature_valid: Mapped[bool] = mapped_column(Boolean, default=False)
    payload: Mapped[str] = mapped_column(Text)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)


class CustomerNotification(Base):
    """A status change shown to the buyer on the site."""

    __tablename__ = "customer_notifications"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(100), index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    group_id: Mapped[int | None] = mapped_column(
        ForeignKey("fulfillment_groups.id", ondelete="CASCADE")
    )
    status: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ---------- Customer accounts (app/accounts.py) ----------


class Customer(Base):
    """A buyer's account: phone number and password, with what they keep on the site."""

    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    # +998901234567: the login.
    phone: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    # None for an account made through Telegram until the buyer sets a password.
    password_hash: Mapped[str | None] = mapped_column(String(300))
    # Confirmed when Telegram shares the number (app/telegram_login.py), or later by SMS.
    phone_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    telegram_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    telegram_username: Mapped[str | None] = mapped_column(String(64))
    # Order news in the bot (app/tg_app.py), and the language the bot writes in (uz, ru, en).
    telegram_notify: Mapped[bool] = mapped_column(Boolean, default=True, server_default=sa_true())
    language: Mapped[str | None] = mapped_column(String(5))
    # Raised by "log out everywhere" and a password change: older logins stop working.
    session_version: Mapped[int] = mapped_column(Integer, default=1)
    # The buyer's cars and favourite sellers, the same on every device.
    garage: Mapped[list] = mapped_column(JSON, default=list)
    favourite_sellers: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    addresses: Mapped[list[CustomerAddress]] = relationship(
        back_populates="customer", cascade="all, delete-orphan",
        order_by="(CustomerAddress.is_default.desc(), CustomerAddress.id)",
    )


class CustomerAddress(Base):
    """A saved delivery address, offered at checkout."""

    __tablename__ = "customer_addresses"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), index=True)
    label: Mapped[str | None] = mapped_column(String(60))  # "Uy", "Ish"
    region: Mapped[str] = mapped_column(String(100))
    district: Mapped[str] = mapped_column(String(150))
    street: Mapped[str] = mapped_column(String(300))
    building: Mapped[str] = mapped_column(String(50))
    apartment: Mapped[str | None] = mapped_column(String(50))
    details: Mapped[str | None] = mapped_column(Text)
    courier_note: Mapped[str | None] = mapped_column(Text)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    customer: Mapped[Customer] = relationship(back_populates="addresses")


class TelegramLogin(Base):
    """One "log in with Telegram": the site's request, the bot's code, used once."""

    __tablename__ = "telegram_logins"

    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str | None] = mapped_column(String(100))
    # PENDING -> CODE_SENT -> USED, or FAILED after too many wrong codes.
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
    telegram_id: Mapped[int | None] = mapped_column(BigInteger, index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"))
    code_hash: Mapped[str | None] = mapped_column(String(128))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SmsCode(Base):
    """One SMS code: to sign in, or to confirm a new phone number on the profile. Used once."""

    __tablename__ = "sms_codes"

    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    phone: Mapped[str] = mapped_column(String(20), index=True)
    # LOGIN, or PHONE for changing a signed-in buyer's number.
    purpose: Mapped[str] = mapped_column(String(10), default="LOGIN")
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"))
    # SENT -> VERIFIED (a new phone: the name is asked next) -> USED; FAILED after five wrong
    # codes or when the SMS could not be sent.
    status: Mapped[str] = mapped_column(String(10), default="SENT")
    code_hash: Mapped[str] = mapped_column(String(128))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    client_ip: Mapped[str | None] = mapped_column(String(64), index=True)
    session_id: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OfferChange(Base):
    """A price, stock or visibility change made by hand: by the seller in their panel or by
    staff in the control panel. Price-list imports keep their own history."""

    __tablename__ = "offer_changes"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    offer_id: Mapped[int] = mapped_column(
        ForeignKey("supplier_offers.id", ondelete="CASCADE"), index=True
    )
    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE"), index=True
    )
    # price, stock_qty or is_active
    field: Mapped[str] = mapped_column(String(20))
    old_value: Mapped[str | None] = mapped_column(String(40))
    new_value: Mapped[str | None] = mapped_column(String(40))
    # SELLER or STAFF
    actor: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    offer: Mapped[SupplierOffer] = relationship()
