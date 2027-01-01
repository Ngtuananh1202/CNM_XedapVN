import os
import re
import unicodedata
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.security import authenticate_admin, create_admin_token, require_admin
from app.database import get_db
from app.models import Category, InventoryMovement, Product, ProductImage, ProductVariant, Voucher
from app.schemas import (
    AdminLogin,
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
    InventoryAdjustment,
    InventoryMovementRead,
    ProductImageCreateResponse,
    ProductImageRead,
    ProductCreate,
    ProductRead,
    ProductUpdate,
    TokenResponse,
    VariantCreate,
    VariantRead,
    VariantUpdate,
    VoucherCreate,
    VoucherRead,
    VoucherUpdate,
)


router = APIRouter(prefix="/admin", tags=["admin"])
Admin = Annotated[dict[str, str], Depends(require_admin)]
DbSession = Annotated[Session, Depends(get_db)]
MAX_IMAGE_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}


def slugify(value: str) -> str:
    value = value.replace("đ", "d").replace("Đ", "D")
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not slug:
        raise HTTPException(status_code=422, detail="Name must contain letters or numbers")
    return slug


def commit_or_conflict(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A category, product slug, SKU, or voucher code already exists, or the data violates a database constraint",
        ) from exc


def get_product_or_404(db: Session, product_id: int) -> Product:
    product = db.scalar(
        select(Product)
        .options(selectinload(Product.variants), selectinload(Product.images), joinedload(Product.category))
        .where(Product.id == product_id)
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


def get_variant_or_404(db: Session, variant_id: int) -> ProductVariant:
    variant = db.get(ProductVariant, variant_id)
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    return variant


def get_voucher_or_404(db: Session, voucher_id: int) -> Voucher:
    voucher = db.get(Voucher, voucher_id)
    if not voucher:
        raise HTTPException(status_code=404, detail="Voucher not found")
    return voucher


def product_read(product: Product) -> ProductRead:
    return ProductRead(
        id=product.id,
        category_id=product.category_id,
        category_name=product.category.name,
        name=product.name,
        slug=product.slug,
        brand=product.brand,
        description=product.description,
        is_active=product.is_active,
        variants=[VariantRead.model_validate(variant) for variant in product.variants],
        images=[ProductImageRead.model_validate(image) for image in product.images],
    )


@router.post("/auth/login", response_model=TokenResponse)
def admin_login(credentials: AdminLogin):
    email = authenticate_admin(credentials)
    return {"access_token": create_admin_token(email), "token_type": "bearer"}


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(_: Admin, db: DbSession):
    return db.scalars(select(Category).order_by(Category.name)).all()


@router.post("/categories", response_model=CategoryRead, status_code=201)
def create_category(payload: CategoryCreate, _: Admin, db: DbSession):
    category = Category(
        name=payload.name.strip(),
        slug=slugify(payload.slug or payload.name),
        description=payload.description,
        is_active=payload.is_active,
    )
    db.add(category)
    commit_or_conflict(db)
    db.refresh(category)
    return category


@router.patch("/categories/{category_id}", response_model=CategoryRead)
def update_category(category_id: int, payload: CategoryUpdate, _: Admin, db: DbSession):
    category = db.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    changes = payload.model_dump(exclude_unset=True)
    if "name" in changes and changes["name"] is not None:
        changes["name"] = changes["name"].strip()
        if "slug" not in changes:
            changes["slug"] = slugify(changes["name"])
    if changes.get("slug"):
        changes["slug"] = slugify(changes["slug"])
    for key, value in changes.items():
        setattr(category, key, value)
    commit_or_conflict(db)
    db.refresh(category)
    return category


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int, _: Admin, db: DbSession):
    category = db.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    if db.scalar(select(Product.id).where(Product.category_id == category_id).limit(1)):
        raise HTTPException(status_code=409, detail="Move or delete products before deleting this category")
    db.delete(category)
    db.commit()


@router.get("/products", response_model=list[ProductRead])
def list_products(_: Admin, db: DbSession):
    products = db.scalars(
        select(Product)
        .options(joinedload(Product.category), selectinload(Product.variants), selectinload(Product.images))
        .order_by(Product.created_at.desc())
    ).all()
    return [product_read(product) for product in products]


@router.post("/products", response_model=ProductRead, status_code=201)
def create_product(payload: ProductCreate, _: Admin, db: DbSession):
    if not db.get(Category, payload.category_id):
        raise HTTPException(status_code=404, detail="Category not found")
    product = Product(
        category_id=payload.category_id,
        name=payload.name.strip(),
        slug=slugify(payload.slug or payload.name),
        brand=payload.brand,
        description=payload.description,
        is_active=payload.is_active,
    )
    db.add(product)
    commit_or_conflict(db)
    return product_read(get_product_or_404(db, product.id))


@router.patch("/products/{product_id}", response_model=ProductRead)
def update_product(product_id: int, payload: ProductUpdate, _: Admin, db: DbSession):
    product = get_product_or_404(db, product_id)
    changes = payload.model_dump(exclude_unset=True)
    if "category_id" in changes and changes["category_id"] and not db.get(Category, changes["category_id"]):
        raise HTTPException(status_code=404, detail="Category not found")
    if "name" in changes and changes["name"] is not None:
        changes["name"] = changes["name"].strip()
        if "slug" not in changes:
            changes["slug"] = slugify(changes["name"])
    if changes.get("slug"):
        changes["slug"] = slugify(changes["slug"])
    for key, value in changes.items():
        setattr(product, key, value)
    commit_or_conflict(db)
    return product_read(get_product_or_404(db, product_id))


@router.delete("/products/{product_id}", status_code=204)
def archive_product(product_id: int, _: Admin, db: DbSession):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    product.is_active = False
    db.commit()


@router.post("/products/{product_id}/variants", response_model=VariantRead, status_code=201)
def create_variant(product_id: int, payload: VariantCreate, admin: Admin, db: DbSession):
    if not db.get(Product, product_id):
        raise HTTPException(status_code=404, detail="Product not found")
    variant = ProductVariant(product_id=product_id, **payload.model_dump())
    db.add(variant)
    if variant.stock > 0:
        db.add(
            InventoryMovement(
                variant=variant,
                quantity_change=variant.stock,
                stock_after=variant.stock,
                reason="Initial stock",
                admin_email=admin["email"],
            )
        )
    commit_or_conflict(db)
    db.refresh(variant)
    return variant


@router.patch("/variants/{variant_id}", response_model=VariantRead)
def update_variant(variant_id: int, payload: VariantUpdate, _: Admin, db: DbSession):
    variant = get_variant_or_404(db, variant_id)
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(variant, key, value)
    commit_or_conflict(db)
    db.refresh(variant)
    return variant


@router.delete("/variants/{variant_id}", status_code=204)
def delete_variant(variant_id: int, _: Admin, db: DbSession):
    variant = get_variant_or_404(db, variant_id)
    if variant.movements:
        raise HTTPException(status_code=409, detail="A variant with inventory history cannot be deleted")
    db.delete(variant)
    db.commit()


@router.post("/products/{product_id}/images", response_model=ProductImageCreateResponse, status_code=201)
def upload_product_image(
    product_id: int,
    _: Admin,
    db: DbSession,
    image: UploadFile = File(...),
):
    if not db.get(Product, product_id):
        raise HTTPException(status_code=404, detail="Product not found")
    extension = IMAGE_TYPES.get(image.content_type or "")
    if not extension:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, WebP, and GIF images are accepted")
    content = image.file.read(MAX_IMAGE_BYTES + 1)
    if not content or len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image must be between 1 byte and 5 MB")
    upload_dir = Path(os.getenv("UPLOAD_DIR", "uploads")).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{extension}"
    (upload_dir / filename).write_bytes(content)
    image_url = f"/uploads/{filename}"
    record = ProductImage(product_id=product_id, image_url=image_url)
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "image_url": record.image_url}


@router.delete("/products/{product_id}/images/{image_id}", status_code=204)
def delete_product_image(product_id: int, image_id: int, _: Admin, db: DbSession):
    image = db.scalar(
        select(ProductImage).where(ProductImage.id == image_id, ProductImage.product_id == product_id)
    )
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    upload_dir = Path(os.getenv("UPLOAD_DIR", "uploads")).resolve()
    file_path = (upload_dir / Path(image.image_url).name).resolve()
    if file_path.parent == upload_dir and file_path.exists():
        file_path.unlink()
    db.delete(image)
    db.commit()


@router.get("/inventory/low-stock", response_model=list[ProductRead])
def low_stock_products(
    _: Admin,
    db: DbSession,
    threshold: int = Query(default=5, ge=0, le=10000),
):
    products = db.scalars(
        select(Product)
        .join(ProductVariant)
        .where(ProductVariant.stock <= threshold)
        .options(joinedload(Product.category), selectinload(Product.variants), selectinload(Product.images))
        .distinct()
        .order_by(Product.name)
    ).all()
    return [product_read(product) for product in products]


@router.get("/inventory/movements", response_model=list[InventoryMovementRead])
def list_inventory_movements(_: Admin, db: DbSession, limit: int = Query(default=100, ge=1, le=500)):
    movements = db.scalars(
        select(InventoryMovement)
        .options(joinedload(InventoryMovement.variant).joinedload(ProductVariant.product))
        .order_by(InventoryMovement.created_at.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": movement.id,
            "variant_id": movement.variant_id,
            "product_name": movement.variant.product.name,
            "sku": movement.variant.sku,
            "quantity_change": movement.quantity_change,
            "stock_after": movement.stock_after,
            "reason": movement.reason,
            "admin_email": movement.admin_email,
            "created_at": movement.created_at,
        }
        for movement in movements
    ]


@router.post("/inventory/adjustments", response_model=InventoryMovementRead, status_code=201)
def adjust_inventory(payload: InventoryAdjustment, admin: Admin, db: DbSession):
    variant = db.scalar(
        select(ProductVariant)
        .where(ProductVariant.id == payload.variant_id)
        .with_for_update()
    )
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    new_stock = variant.stock + payload.quantity_change
    if new_stock < 0:
        raise HTTPException(status_code=409, detail="Inventory cannot be reduced below zero")
    variant.stock = new_stock
    movement = InventoryMovement(
        variant=variant,
        quantity_change=payload.quantity_change,
        stock_after=new_stock,
        reason=payload.reason.strip(),
        admin_email=admin["email"],
    )
    db.add(movement)
    db.commit()
    db.refresh(movement)
    return {
        "id": movement.id,
        "variant_id": variant.id,
        "product_name": variant.product.name,
        "sku": variant.sku,
        "quantity_change": movement.quantity_change,
        "stock_after": movement.stock_after,
        "reason": movement.reason,
        "admin_email": movement.admin_email,
        "created_at": movement.created_at,
    }


@router.get("/vouchers", response_model=list[VoucherRead])
def list_vouchers(_: Admin, db: DbSession):
    return db.scalars(select(Voucher).order_by(Voucher.created_at.desc())).all()


@router.post("/vouchers", response_model=VoucherRead, status_code=201)
def create_voucher(payload: VoucherCreate, _: Admin, db: DbSession):
    voucher = Voucher(**payload.model_dump())
    db.add(voucher)
    commit_or_conflict(db)
    db.refresh(voucher)
    return voucher


@router.patch("/vouchers/{voucher_id}", response_model=VoucherRead)
def update_voucher(voucher_id: int, payload: VoucherUpdate, _: Admin, db: DbSession):
    voucher = get_voucher_or_404(db, voucher_id)
    changes = payload.model_dump(exclude_unset=True)
    candidate = {
        "discount_type": changes.get("discount_type", voucher.discount_type),
        "discount_value": changes.get("discount_value", voucher.discount_value),
        "starts_at": changes.get("starts_at", voucher.starts_at),
        "ends_at": changes.get("ends_at", voucher.ends_at),
        "usage_limit": changes.get("usage_limit", voucher.usage_limit),
    }
    if candidate["ends_at"] <= candidate["starts_at"]:
        raise HTTPException(status_code=422, detail="ends_at must be after starts_at")
    if candidate["discount_type"] == "percent" and candidate["discount_value"] > Decimal("100"):
        raise HTTPException(status_code=422, detail="percentage discount cannot exceed 100")
    if candidate["usage_limit"] is not None and candidate["usage_limit"] < voucher.used_count:
        raise HTTPException(status_code=422, detail="usage_limit cannot be below used_count")
    for key, value in changes.items():
        setattr(voucher, key, value)
    commit_or_conflict(db)
    db.refresh(voucher)
    return voucher


@router.delete("/vouchers/{voucher_id}", status_code=204)
def deactivate_voucher(voucher_id: int, _: Admin, db: DbSession):
    voucher = get_voucher_or_404(db, voucher_id)
    voucher.is_active = False
    db.commit()