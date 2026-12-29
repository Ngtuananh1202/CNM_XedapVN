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
    SmallInteger,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.chat_message import ChatMessage
    from app.models.product_variant import ProductVariant


class ChatMessageProduct(Base):
    __tablename__ = "chat_message_products"
    __table_args__ = (
        CheckConstraint("display_order >= 1", name="chk_cmp_display_order"),
        UniqueConstraint("message_id", "variant_id", name="uq_cmp_message_variant"),
        UniqueConstraint("message_id", "display_order", name="uq_cmp_message_order"),
        Index("idx_cmp_variant_click", "variant_id", "clicked_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    message_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("chat_messages.id", ondelete="CASCADE", name="fk_cmp_message"),
        nullable=False,
    )
    variant_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("product_variants.id", ondelete="RESTRICT", name="fk_cmp_variant"),
        nullable=False,
    )
    display_order: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    clicked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    message: Mapped[ChatMessage] = relationship(back_populates="recommended_products")
    variant: Mapped[ProductVariant] = relationship()