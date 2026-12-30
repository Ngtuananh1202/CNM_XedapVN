from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, Identity, String, func
from sqlalchemy.dialects.postgresql import ENUM as PgENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.cart_item import CartItem
    from app.models.chat_conversation import ChatConversation
    from app.models.email_log import EmailLog
    from app.models.order import Order
    from app.models.social_account import SocialAccount
    from app.models.user_address import UserAddress
    from app.models.user_session import UserSession
    from app.models.user_token import UserToken


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = LOWER(email)", name="chk_users_email_lower"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    user_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(
        PgENUM("USER", "ADMIN", name="user_role", create_type=False),
        nullable=False,
        default="USER",
        server_default="USER",
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(191), unique=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    account_status: Mapped[str] = mapped_column(
        PgENUM("PENDING", "ACTIVE", "LOCKED", name="account_status_enum", create_type=False),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lock_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    social_accounts: Mapped[list[SocialAccount]] = relationship(back_populates="user")
    tokens: Mapped[list[UserToken]] = relationship(back_populates="user")
    sessions: Mapped[list[UserSession]] = relationship(back_populates="user")
    addresses: Mapped[list[UserAddress]] = relationship(back_populates="user")
    cart_items: Mapped[list[CartItem]] = relationship(back_populates="user")
    orders: Mapped[list[Order]] = relationship(
        foreign_keys="Order.user_id", back_populates="user"
    )
    email_logs: Mapped[list[EmailLog]] = relationship(back_populates="user")
    chat_conversations: Mapped[list[ChatConversation]] = relationship(back_populates="user")