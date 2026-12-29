from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, Index, Text, func
from sqlalchemy.dialects.postgresql import ENUM as PgENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.chat_conversation import ChatConversation
    from app.models.chat_message_product import ChatMessageProduct


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("idx_chat_messages_conv_created", "conversation_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(
            "chat_conversations.id",
            ondelete="CASCADE",
            name="fk_chat_messages_conversation",
        ),
        nullable=False,
    )
    sender_type: Mapped[str] = mapped_column(
        PgENUM("USER", "BOT", name="chat_sender_type_enum", create_type=False),
        nullable=False,
    )
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    conversation: Mapped[ChatConversation] = relationship(back_populates="messages")
    recommended_products: Mapped[list[ChatMessageProduct]] = relationship(back_populates="message")