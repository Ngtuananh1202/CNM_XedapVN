from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ENUM as PgENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.product_variant import ProductVariant
    from app.models.user import User


class StockMovement(Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint("balance_after >= 0", name="chk_stock_movements_balance_after"),
        CheckConstraint(
            "(movement_type IN ('IMPORT', 'CANCEL_RESTOCK', 'ADJUST_IN') AND quantity_delta > 0) "
            "OR (movement_type IN ('SALE_DEDUCT', 'ADJUST_OUT') AND quantity_delta < 0)",
            name="chk_stock_movements_delta_sign",
        ),
        Index(
            "idx_stock_movements_variant_created",
            "variant_id",
            text("created_at DESC"),
        ),
        Index(
            "idx_stock_movements_order",
            "order_id",
            postgresql_where=text("order_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    variant_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("product_variants.id", ondelete="RESTRICT", name="fk_stock_movements_variant"),
        nullable=False,
    )
    order_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("orders.id", ondelete="SET NULL", name="fk_stock_movements_order"),
        nullable=True,
    )
    movement_type: Mapped[str] = mapped_column(
        PgENUM(
            "IMPORT",
            "SALE_DEDUCT",
            "CANCEL_RESTOCK",
            "ADJUST_IN",
            "ADJUST_OUT",
            name="stock_movement_type_enum",
            create_type=False,
        ),
        nullable=False,
    )
    quantity_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="SET NULL", name="fk_stock_movements_created_by"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    variant: Mapped[ProductVariant] = relationship(back_populates="stock_movements")
    order: Mapped[Order | None] = relationship()
    creator: Mapped[User | None] = relationship(foreign_keys=[created_by])