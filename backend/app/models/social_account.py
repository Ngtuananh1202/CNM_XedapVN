from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ENUM as PgENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class SocialAccount(Base):
    __tablename__ = "social_accounts"
    __table_args__ = (
        UniqueConstraint("provider", "provider_user_id", name="uq_social_provider_uid"),
        UniqueConstraint("user_id", "provider", name="uq_social_user_provider"),
        CheckConstraint(
            "provider_email IS NULL OR provider_email = LOWER(provider_email)",
            name="chk_social_email_lower",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE", name="fk_social_accounts_user"),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(
        PgENUM("GOOGLE", "FACEBOOK", name="social_provider_enum", create_type=False),
        nullable=False,
    )
    provider_user_id: Mapped[str] = mapped_column(String(120), nullable=False)
    provider_email: Mapped[str | None] = mapped_column(String(191), nullable=True)
    linked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="social_accounts")