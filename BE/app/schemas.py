from datetime import datetime, timezone
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def reject_explicit_null(model: BaseModel, fields: tuple[str, ...]) -> None:
    for field in fields:
        if field in model.model_fields_set and getattr(model, field) is None:
            raise ValueError(f"{field} cannot be null")


class AdminLogin(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str | None = Field(default=None, max_length=140)
    description: str | None = None
    is_active: bool = True


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    slug: str | None = Field(default=None, max_length=140)
    description: str | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def require_non_nullable_fields(self):
        reject_explicit_null(self, ("name", "slug", "is_active"))
        return self


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class VariantCreate(BaseModel):
    color: str = Field(min_length=1, max_length=80)
    size: str = Field(min_length=1, max_length=80)
    sku: str = Field(min_length=1, max_length=80)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    stock: int = Field(default=0, ge=0)

    @field_validator("color", "size")
    @classmethod
    def normalize_variant_label(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("value cannot be blank")
        return value

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("SKU cannot be blank")
        return value


class VariantUpdate(BaseModel):
    color: str | None = Field(default=None, min_length=1, max_length=80)
    size: str | None = Field(default=None, min_length=1, max_length=80)
    sku: str | None = Field(default=None, min_length=1, max_length=80)
    price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)

    @field_validator("color", "size")
    @classmethod
    def normalize_variant_label(cls, value: str | None) -> str | None:
        value = value.strip() if value is not None else None
        if value == "":
            raise ValueError("value cannot be blank")
        return value

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str | None) -> str | None:
        value = value.strip().upper() if value is not None else None
        if value == "":
            raise ValueError("SKU cannot be blank")
        return value

    @model_validator(mode="after")
    def require_non_nullable_fields(self):
        reject_explicit_null(self, ("color", "size", "sku", "price"))
        return self


class VariantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    color: str
    size: str
    sku: str
    price: Decimal
    stock: int


class ProductCreate(BaseModel):
    category_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=180)
    slug: str | None = Field(default=None, max_length=200)
    brand: str | None = Field(default=None, max_length=120)
    description: str | None = None
    is_active: bool = True


class ProductUpdate(BaseModel):
    category_id: int | None = Field(default=None, gt=0)
    name: str | None = Field(default=None, min_length=2, max_length=180)
    slug: str | None = Field(default=None, max_length=200)
    brand: str | None = Field(default=None, max_length=120)
    description: str | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def require_non_nullable_fields(self):
        reject_explicit_null(self, ("category_id", "name", "slug", "is_active"))
        return self


class ProductImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    image_url: str


class ProductImageCreateResponse(BaseModel):
    id: int
    image_url: str


class ProductRead(BaseModel):
    id: int
    category_id: int
    category_name: str
    name: str
    slug: str
    brand: str | None
    description: str | None
    is_active: bool
    variants: list[VariantRead]
    images: list[ProductImageRead]


class InventoryAdjustment(BaseModel):
    variant_id: int = Field(gt=0)
    quantity_change: int
    reason: str = Field(min_length=3, max_length=255)

    @field_validator("quantity_change")
    @classmethod
    def quantity_must_change(cls, value: int) -> int:
        if value == 0:
            raise ValueError("quantity_change cannot be zero")
        return value

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("reason cannot be blank")
        return value


class InventoryMovementRead(BaseModel):
    id: int
    variant_id: int
    product_name: str
    sku: str
    quantity_change: int
    stock_after: int
    reason: str
    admin_email: str
    created_at: datetime


class VoucherCreate(BaseModel):
    code: str = Field(min_length=3, max_length=50)
    discount_type: str
    discount_value: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    min_order_total: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=2)
    starts_at: datetime
    ends_at: datetime
    usage_limit: int | None = Field(default=None, ge=1)
    is_active: bool = True

    @field_validator("starts_at", "ends_at")
    @classmethod
    def normalize_datetimes(cls, value: datetime) -> datetime:
        return utc_naive(value)

    @field_validator("discount_type")
    @classmethod
    def validate_discount_type(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"percent", "fixed"}:
            raise ValueError("discount_type must be 'percent' or 'fixed'")
        return normalized

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        normalized = value.strip().upper()
        if len(normalized) < 3:
            raise ValueError("code must contain at least 3 non-space characters")
        return normalized

    @model_validator(mode="after")
    def validate_period_and_discount(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        if self.discount_type == "percent" and self.discount_value > 100:
            raise ValueError("percentage discount cannot exceed 100")
        return self


class VoucherUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=3, max_length=50)
    discount_type: str | None = None
    discount_value: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    min_order_total: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    usage_limit: int | None = Field(default=None, ge=1)
    is_active: bool | None = None

    @field_validator("starts_at", "ends_at")
    @classmethod
    def normalize_datetimes(cls, value: datetime | None) -> datetime | None:
        return utc_naive(value) if value is not None else None

    @field_validator("discount_type")
    @classmethod
    def validate_discount_type(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip().lower()
        if normalized not in {"percent", "fixed"}:
            raise ValueError("discount_type must be 'percent' or 'fixed'")
        return normalized

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if len(normalized) < 3:
            raise ValueError("code must contain at least 3 non-space characters")
        return normalized

    @model_validator(mode="after")
    def require_non_nullable_fields(self):
        reject_explicit_null(
            self,
            (
                "code",
                "discount_type",
                "discount_value",
                "min_order_total",
                "starts_at",
                "ends_at",
                "is_active",
            ),
        )
        return self


class VoucherRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    discount_type: str
    discount_value: Decimal
    min_order_total: Decimal
    starts_at: datetime
    ends_at: datetime
    usage_limit: int | None
    used_count: int
    is_active: bool
