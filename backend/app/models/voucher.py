from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Identity,
    Integer,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ENUM as PgENUM
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Voucher(Base):
    __tablename__ = "vouchers"
    __table_args__ = (
        CheckConstraint(r"code = UPPER(code) AND code !~ '\s'", name="chk_vouchers_code_format"),
        CheckConstraint("discount_value >= 0", name="chk_vouchers_discount_value"),
        CheckConstraint(
            "discount_type <> 'PERCENT' OR discount_value <= 100",
            name="chk_vouchers_percent_max",
        ),
        CheckConstraint("min_order_amount >= 0", name="chk_vouchers_min_order"),
        CheckConstraint(
            "max_discount_amount IS NULL OR max_discount_amount >= 0",
            name="chk_vouchers_max_discount",
        ),
        CheckConstraint(
            "(usage_limit IS NULL OR usage_limit > 0) "
            "AND per_user_limit > 0 "
            "AND used_count >= 0 "
            "AND (usage_limit IS NULL OR used_count <= usage_limit)",
            name="chk_vouchers_usage_limits",
        ),
        CheckConstraint("end_at > start_at", name="chk_vouchers_date_range"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    discount_type: Mapped[str] = mapped_column(
        PgENUM(
            "PERCENT",
            "FIXED_AMOUNT",
            "FREE_SHIPPING",
            name="voucher_discount_type_enum",
            create_type=False,
        ),
        nullable=False,
    )
    discount_value: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    min_order_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default=text("0.00")
    )
    max_discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(15, 2), nullable=True)
    usage_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    per_user_limit: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
    used_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )