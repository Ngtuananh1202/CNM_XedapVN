from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ENUM as PgENUM
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.product_image import ProductImage
    from app.models.product_variant import ProductVariant


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("base_price >= 0", name="chk_products_base_price"),
        CheckConstraint("warranty_months BETWEEN 0 AND 255", name="chk_products_warranty_months"),
        Index("idx_products_category_active", "category_id", "is_active"),
        Index("idx_products_brand_active", "brand", "is_active"),
        Index("idx_products_type_active_price", "product_type", "is_active", "base_price"),
        Index(
            "idx_products_featured",
            "id",
            postgresql_where=text("is_featured = TRUE AND is_active = TRUE"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    category_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("categories.id", ondelete="RESTRICT", name="fk_products_category"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(220), unique=True, nullable=False)
    brand: Mapped[str] = mapped_column(String(80), nullable=False)
    product_type: Mapped[str] = mapped_column(
        PgENUM("BIKE", "PART", "ACCESSORY", name="product_type_enum", create_type=False),
        nullable=False,
    )
    short_description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    technical_specs: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    base_price: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    warranty_months: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=12, server_default=text("12")
    )
    is_featured: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    category: Mapped[Category] = relationship(back_populates="products")
    variants: Mapped[list[ProductVariant]] = relationship(back_populates="product")
    images: Mapped[list[ProductImage]] = relationship(back_populates="product")