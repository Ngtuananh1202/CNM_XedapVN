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
    SmallInteger,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ENUM as PgENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.chat_message import ChatMessage
    from app.models.user import User


class ChatConversation(Base):
    __tablename__ = "chat_conversations"
    __table_args__ = (
        CheckConstraint(
            "guest_session_id IS NULL OR guest_session_id ~ '^[0-9a-fA-F]{64}$'",
            name="chk_chat_conv_guest_hash_hex",
        ),
        CheckConstraint(
            "user_id IS NOT NULL OR guest_session_id IS NOT NULL",
            name="chk_chat_conv_owner",
        ),
        CheckConstraint(
            "rider_height_cm IS NULL OR rider_height_cm BETWEEN 80 AND 230",
            name="chk_chat_conv_height",
        ),
        CheckConstraint(
            "(budget_min IS NULL OR budget_min >= 0) "
            "AND (budget_max IS NULL OR budget_max >= 0) "
            "AND (budget_min IS NULL OR budget_max IS NULL OR budget_min <= budget_max)",
            name="chk_chat_conv_budget",
        ),
        Index("idx_chat_conv_user", "user_id", text("last_message_at DESC")),
        Index("idx_chat_conv_guest", "guest_session_id", text("last_message_at DESC")),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT", name="fk_chat_conv_user"),
        nullable=True,
    )
    guest_session_id: Mapped[str | None] = mapped_column(CHAR(64), nullable=True)
    rider_height_cm: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    budget_min: Mapped[Decimal | None] = mapped_column(Numeric(15, 2), nullable=True)
    budget_max: Mapped[Decimal | None] = mapped_column(Numeric(15, 2), nullable=True)
    status: Mapped[str] = mapped_column(
        PgENUM("OPEN", "CLOSED", name="chat_conversation_status_enum", create_type=False),
        nullable=False,
        default="OPEN",
        server_default="OPEN",
    )
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User | None] = relationship(back_populates="chat_conversations")
    messages: Mapped[list[ChatMessage]] = relationship(back_populates="conversation")