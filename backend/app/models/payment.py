from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CHAR,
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
    from app.models.order import Order


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("card_last4 IS NULL OR card_last4 ~ '^[0-9]{4}$'", name="chk_payments_card_last4"),
        CheckConstraint("amount >= 0", name="chk_payments_amount"),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="chk_payments_currency"),
        CheckConstraint(
            "refund_amount IS NULL OR (refund_amount >= 0 AND refund_amount <= amount)",
            name="chk_payments_refund_amount",
        ),
        Index("idx_payments_order_created", "order_id", text("created_at DESC")),
        Index("idx_payments_status_paid_at", "payment_status", "paid_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    order_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("orders.id", ondelete="RESTRICT", name="fk_payments_order"),
        nullable=False,
    )
    payment_intent_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    checkout_session_id: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    payment_method_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    card_brand: Mapped[str | None] = mapped_column(String(30), nullable=True)
    card_last4: Mapped[str | None] = mapped_column(CHAR(4), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        CHAR(3), nullable=False, default="VND", server_default="VND"
    )
    payment_status: Mapped[str] = mapped_column(
        PgENUM(
            "PENDING",
            "PROCESSING",
            "REQUIRES_ACTION",
            "SUCCEEDED",
            "FAILED",
            "EXPIRED",
            name="payment_status_enum",
            create_type=False,
        ),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
    )
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    refund_code: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    refund_amount: Mapped[Decimal | None] = mapped_column(Numeric(15, 2), nullable=True)
    refund_status: Mapped[str] = mapped_column(
        PgENUM("NONE", "PENDING", "SUCCEEDED", "FAILED", name="refund_status_enum", create_type=False),
        nullable=False,
        default="NONE",
        server_default="NONE",
    )
    refund_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_webhook_event_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    order: Mapped[Order] = relationship(back_populates="payments")