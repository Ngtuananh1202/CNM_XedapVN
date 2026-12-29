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
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ENUM as PgENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.user import User


class EmailLog(Base):
    __tablename__ = "email_logs"
    __table_args__ = (
        CheckConstraint(
            "recipient_email = LOWER(recipient_email)",
            name="chk_email_logs_recipient_lower",
        ),
        Index("idx_email_logs_user_created", "user_id", text("created_at DESC")),
        Index("idx_email_logs_order_created", "order_id", text("created_at DESC")),
        Index("idx_email_logs_status_created", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="SET NULL", name="fk_email_logs_user"),
        nullable=True,
    )
    order_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("orders.id", ondelete="SET NULL", name="fk_email_logs_order"),
        nullable=True,
    )
    recipient_email: Mapped[str] = mapped_column(String(191), nullable=False)
    email_type: Mapped[str] = mapped_column(
        PgENUM(
            "VERIFY_EMAIL",
            "RESET_PASSWORD",
            "ORDER_CREATED",
            "PAYMENT_SUCCEEDED",
            "PAYMENT_FAILED",
            "ORDER_STATUS_UPDATED",
            "ORDER_CANCELLED",
            name="email_type_enum",
            create_type=False,
        ),
        nullable=False,
    )
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(
        PgENUM("PENDING", "SENT", "FAILED", name="email_status_enum", create_type=False),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
    )
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User | None] = relationship(back_populates="email_logs")
    order: Mapped[Order | None] = relationship(back_populates="email_logs")