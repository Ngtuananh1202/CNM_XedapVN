from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.product import Product
    from app.models.product_image import ProductImage
    from app.models.stock_movement import StockMovement


class ProductVariant(Base):
    __tablename__ = "product_variants"
    __table_args__ = (
        CheckConstraint("price >= 0", name="chk_variant_price"),
        CheckConstraint(
            "compare_at_price IS NULL OR compare_at_price >= 0",
            name="chk_variant_compare_price",
        ),
        CheckConstraint(
            "stock_quantity >= 0 AND stock_reserved >= 0 AND low_stock_threshold >= 0",
            name="chk_variant_stock_non_negative",
        ),
        CheckConstraint("stock_quantity >= stock_reserved", name="chk_variant_stock_balance"),
        CheckConstraint(
            "(min_height_cm IS NULL AND max_height_cm IS NULL) "
            "OR (min_height_cm IS NOT NULL AND max_height_cm IS NOT NULL "
            "AND min_height_cm BETWEEN 80 AND 230 "
            "AND max_height_cm BETWEEN 80 AND 230 "
            "AND min_height_cm <= max_height_cm)",
            name="chk_variant_height_range",
        ),
        Index("idx_variants_product_active", "product_id", "is_active"),
        Index(
            "idx_variants_chatbot_filter",
            "is_active",
            "price",
            "min_height_cm",
            "max_height_cm",
        ),
        Index("idx_variants_low_stock", "is_active", "stock_quantity", "low_stock_threshold"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    product_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("products.id", ondelete="RESTRICT", name="fk_product_variants_product"),
        nullable=False,
    )
    sku: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    color: Mapped[str | None] = mapped_column(String(50), nullable=True)
    frame_size: Mapped[str | None] = mapped_column(String(20), nullable=True)
    min_height_cm: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    max_height_cm: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    compare_at_price: Mapped[Decimal | None] = mapped_column(Numeric(15, 2), nullable=True)
    stock_quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    stock_reserved: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    low_stock_threshold: Mapped[int] = mapped_column(
        Integer, nullable=False, default=5, server_default=text("5")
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

    product: Mapped[Product] = relationship(back_populates="variants")
    images: Mapped[list[ProductImage]] = relationship(back_populates="variant")
    stock_movements: Mapped[list[StockMovement]] = relationship(back_populates="variant")