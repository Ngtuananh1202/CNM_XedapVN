from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ENUM as PgENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.email_log import EmailLog
    from app.models.order_item import OrderItem
    from app.models.order_status_log import OrderStatusLog
    from app.models.payment import Payment
    from app.models.user import User
    from app.models.voucher import Voucher


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "subtotal_amount >= 0 AND discount_amount >= 0 "
            "AND shipping_fee >= 0 AND total_amount >= 0",
            name="chk_orders_amounts_non_negative",
        ),
        CheckConstraint(
            "total_amount = subtotal_amount - discount_amount + shipping_fee",
            name="chk_orders_total_formula",
        ),
        Index("idx_orders_user_created", "user_id", text("created_at DESC")),
        Index("idx_orders_status_created", "order_status", text("created_at DESC")),
        Index(
            "idx_orders_pending_expire",
            "payment_status",
            "reserved_until",
            postgresql_where=text("order_status = 'PENDING_PAYMENT' AND reserved_until IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    order_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT", name="fk_orders_user"),
        nullable=False,
    )
    voucher_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("vouchers.id", ondelete="SET NULL", name="fk_orders_voucher"),
        nullable=True,
    )
    voucher_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    recipient_name: Mapped[str] = mapped_column(String(120), nullable=False)
    recipient_phone: Mapped[str] = mapped_column(String(20), nullable=False)
    shipping_province: Mapped[str] = mapped_column(String(100), nullable=False)
    shipping_district: Mapped[str] = mapped_column(String(100), nullable=False)
    shipping_ward: Mapped[str] = mapped_column(String(100), nullable=False)
    shipping_street: Mapped[str] = mapped_column(String(255), nullable=False)
    order_status: Mapped[str] = mapped_column(
        PgENUM(
            "PENDING_PAYMENT",
            "CONFIRMED",
            "INSPECTING",
            "SHIPPING",
            "COMPLETED",
            "CANCELLED",
            name="order_status_enum",
            create_type=False,
        ),
        nullable=False,
        default="PENDING_PAYMENT",
        server_default="PENDING_PAYMENT",
    )
    payment_status: Mapped[str] = mapped_column(
        PgENUM(
            "UNPAID",
            "PROCESSING",
            "PAID",
            "FAILED",
            "EXPIRED",
            "REFUNDED",
            name="order_payment_status_enum",
            create_type=False,
        ),
        nullable=False,
        default="UNPAID",
        server_default="UNPAID",
    )
    subtotal_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default=text("0.00")
    )
    shipping_fee: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default=text("0.00")
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    tracking_code: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True)
    carrier_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    customer_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reserved_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    estimated_delivery_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancel_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cancelled_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="SET NULL", name="fk_orders_cancelled_by"),
        nullable=True,
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship(foreign_keys=[user_id], back_populates="orders")
    canceller: Mapped[User | None] = relationship(foreign_keys=[cancelled_by])
    voucher: Mapped[Voucher | None] = relationship()
    items: Mapped[list[OrderItem]] = relationship(back_populates="order")
    status_logs: Mapped[list[OrderStatusLog]] = relationship(back_populates="order")
    payments: Mapped[list[Payment]] = relationship(back_populates="order")
    email_logs: Mapped[list[EmailLog]] = relationship(back_populates="order")