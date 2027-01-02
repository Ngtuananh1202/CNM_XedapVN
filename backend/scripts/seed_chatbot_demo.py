"""Script seed dữ liệu mẫu (DEMO) cho module chatbot RAG UC-03.

Chạy thủ công từ thư mục backend/:
    python -m scripts.seed_chatbot_demo

Script chạy lại nhiều lần không nhân bản dữ liệu (idempotent theo tên/slug/SKU/code).
KHÔNG tự chạy khi khởi động FastAPI.
"""
from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models.category import Category  # noqa: E402
from app.models.chat_faq import ChatFaq  # noqa: E402
from app.models.product import Product  # noqa: E402
from app.models.product_image import ProductImage  # noqa: E402
from app.models.product_variant import ProductVariant  # noqa: E402


DEMO_CATEGORIES = [
    {
        "name": "Xe đạp đường trường",
        "description": "Xe đạp Road tối ưu tốc độ, đi đường nhựa và tập luyện đường trường.",
        "sort_order": 1,
    },
    {
        "name": "Xe đạp địa hình",
        "description": "Xe đạp MTB khung chắc chắn, phuộc nhún, phù hợp đường gồ ghề và leo dốc.",
        "sort_order": 2,
    },
    {
        "name": "Xe đạp đi phố",
        "description": "Xe đạp City / Touring tư thế ngồi thoải mái, di chuyển hàng ngày trong đô thị.",
        "sort_order": 3,
    },
    {
        "name": "Phụ tùng & Phụ kiện",
        "description": "Mũ bảo hiểm, đèn xe, bình nước, lốp, xích và phụ tùng thay thế chính hãng.",
        "sort_order": 4,
    },
]

DEMO_PRODUCTS = [
    {
        "category_name": "Xe đạp đường trường",
        "name": "VeloYellow Strada R1 2026 [DEMO]",
        "slug": "veloyellow-strada-r1-2026-demo",
        "brand": "VeloYellow",
        "product_type": "BIKE",
        "short_description": "Xe đạp đường trường khung nhôm siêu nhẹ, bộ truyền động Shimano Sora 18 tốc độ.",
        "description": (
            "VeloYellow Strada R1 được thiết kế cho người đạp đường trường tầm trung, "
            "khung hợp kim nhôm 6061 đi dây âm sườn, phuộc carbon giảm chấn, phù hợp đi tour và tập luyện."
        ),
        "technical_specs": {
            "frame_material": "Nhôm 6061 đi dây âm",
            "fork": "Carbon T700",
            "groupset": "Shimano Sora R3000 2x9",
            "brake": "Phanh đĩa cơ Tektro",
            "wheel_size": "700x28c",
            "weight_kg": 9.8,
            "riding_style": "đường trường",
        },
        "base_price": Decimal("18500000"),
        "warranty_months": 24,
        "is_featured": True,
        "image_url": "https://images.unsplash.com/photo-1485965120184-e220f721d03e?auto=format&fit=crop&w=800&q=80",
        "variants": [
            {
                "sku": "DEMO-STRADA-R1-S-YLW",
                "color": "Vàng Đen",
                "frame_size": "S (48)",
                "min_height_cm": 158,
                "max_height_cm": 168,
                "price": Decimal("18500000"),
                "stock_quantity": 6,
            },
            {
                "sku": "DEMO-STRADA-R1-M-YLW",
                "color": "Vàng Đen",
                "frame_size": "M (51)",
                "min_height_cm": 167,
                "max_height_cm": 176,
                "price": Decimal("18500000"),
                "stock_quantity": 8,
            },
            {
                "sku": "DEMO-STRADA-R1-L-BLK",
                "color": "Đen Nhám",
                "frame_size": "L (54)",
                "min_height_cm": 175,
                "max_height_cm": 185,
                "price": Decimal("18900000"),
                "stock_quantity": 4,
            },
        ],
    },
    {
        "category_name": "Xe đạp đường trường",
        "name": "Giant Contend AR 3 [DEMO]",
        "slug": "giant-contend-ar-3-demo",
        "brand": "Giant",
        "product_type": "BIKE",
        "short_description": "Xe đạp đường trường đa dụng, khung ALUXX ổn định, lốp 32c êm ái.",
        "description": (
            "Giant Contend AR 3 mang lại sự cân bằng giữa tốc độ đường trường và độ êm trên mặt đường Việt Nam."
        ),
        "technical_specs": {
            "frame_material": "Nhôm ALUXX-Grade",
            "fork": "Composite Carbon",
            "groupset": "Shimano Sora 2x9",
            "brake": "Phanh đĩa cơ",
            "wheel_size": "700x32c",
            "weight_kg": 10.1,
            "riding_style": "đường trường",
        },
        "base_price": Decimal("19900000"),
        "warranty_months": 24,
        "is_featured": True,
        "image_url": "https://images.unsplash.com/photo-1532298229144-0ec0c57515c7?auto=format&fit=crop&w=800&q=80",
        "variants": [
            {
                "sku": "DEMO-CONTEND-AR3-S",
                "color": "Xanh Rêu",
                "frame_size": "S",
                "min_height_cm": 160,
                "max_height_cm": 170,
                "price": Decimal("19900000"),
                "stock_quantity": 5,
            },
            {
                "sku": "DEMO-CONTEND-AR3-M",
                "color": "Ghi Xám",
                "frame_size": "M",
                "min_height_cm": 169,
                "max_height_cm": 179,
                "price": Decimal("19900000"),
                "stock_quantity": 7,
            },
        ],
    },
    {
        "category_name": "Xe đạp địa hình",
        "name": "Trek Marlin 6 Gen 3 [DEMO]",
        "slug": "trek-marlin-6-gen-3-demo",
        "brand": "Trek",
        "product_type": "BIKE",
        "short_description": "Xe đạp địa hình MTB phuộc khóa hành trình, phanh dầu thủy lực.",
        "description": (
            "Trek Marlin 6 Gen 3 phù hợp đường đất, đường đồi và đi làm hàng ngày với bộ truyền động Shimano CUES 10 cấp."
        ),
        "technical_specs": {
            "frame_material": "Nhôm Alpha Silver",
            "fork": "SR Suntour XCT 30 100mm",
            "groupset": "Shimano CUES U6000 10s",
            "brake": "Phanh đĩa thủy lực Tektro",
            "wheel_size": "29 inch",
            "riding_style": "địa hình",
        },
        "base_price": Decimal("16200000"),
        "warranty_months": 24,
        "is_featured": True,
        "image_url": "https://images.unsplash.com/photo-1576435728678-68d0fbf94e91?auto=format&fit=crop&w=800&q=80",
        "variants": [
            {
                "sku": "DEMO-MARLIN6-S-BLU",
                "color": "Xanh Dương",
                "frame_size": "S",
                "min_height_cm": 155,
                "max_height_cm": 166,
                "price": Decimal("16200000"),
                "stock_quantity": 5,
            },
            {
                "sku": "DEMO-MARLIN6-M-BLK",
                "color": "Đen Đỏ",
                "frame_size": "M",
                "min_height_cm": 165,
                "max_height_cm": 176,
                "price": Decimal("16200000"),
                "stock_quantity": 6,
            },
            {
                "sku": "DEMO-MARLIN6-L-GRN",
                "color": "Xanh Lá",
                "frame_size": "L",
                "min_height_cm": 175,
                "max_height_cm": 188,
                "price": Decimal("16500000"),
                "stock_quantity": 3,
            },
        ],
    },
    {
        "category_name": "Xe đạp địa hình",
        "name": "VeloYellow Terra X5 [DEMO]",
        "slug": "veloyellow-terra-x5-demo",
        "brand": "VeloYellow",
        "product_type": "BIKE",
        "short_description": "Xe đạp địa hình phổ thông giá tốt, phanh đĩa dầu, 24 tốc độ.",
        "description": "Lựa chọn tiết kiệm cho người mới chơi MTB, khung nhôm bền bỉ và dễ bảo trì.",
        "technical_specs": {
            "frame_material": "Nhôm 6061",
            "fork": "Phuộc lò xo có khóa 100mm",
            "groupset": "Shimano Tourney/Altus 3x8",
            "brake": "Phanh đĩa thủy lực",
            "wheel_size": "27.5 inch",
            "riding_style": "địa hình",
        },
        "base_price": Decimal("9800000"),
        "warranty_months": 18,
        "is_featured": False,
        "image_url": "https://images.unsplash.com/photo-1511994298241-608e28f14fde?auto=format&fit=crop&w=800&q=80",
        "variants": [
            {
                "sku": "DEMO-TERRA-X5-S",
                "color": "Cam Đen",
                "frame_size": "S (15.5)",
                "min_height_cm": 156,
                "max_height_cm": 168,
                "price": Decimal("9800000"),
                "stock_quantity": 9,
            },
            {
                "sku": "DEMO-TERRA-X5-M",
                "color": "Xám Bạc",
                "frame_size": "M (17)",
                "min_height_cm": 167,
                "max_height_cm": 178,
                "price": Decimal("9800000"),
                "stock_quantity": 7,
            },
        ],
    },
    {
        "category_name": "Xe đạp đi phố",
        "name": "Giant Escape 2 Disc [DEMO]",
        "slug": "giant-escape-2-disc-demo",
        "brand": "Giant",
        "product_type": "BIKE",
        "short_description": "Xe đạp đi phố nhẹ nhàng, tư thế ngồi thẳng lưng, phù hợp đi làm và dạo phố.",
        "description": "Giant Escape 2 Disc trang bị phanh đĩa thủy lực an toàn khi trời mưa, lốp 700x38c êm.",
        "technical_specs": {
            "frame_material": "Nhôm ALUXX",
            "fork": "Hợp kim nhôm",
            "groupset": "Shimano Altus 2x8",
            "brake": "Phanh đĩa thủy lực Tektro",
            "wheel_size": "700x38c",
            "riding_style": "đi phố",
        },
        "base_price": Decimal("12500000"),
        "warranty_months": 24,
        "is_featured": True,
        "image_url": "https://images.unsplash.com/photo-1507035895480-2b3156c31fc8?auto=format&fit=crop&w=800&q=80",
        "variants": [
            {
                "sku": "DEMO-ESCAPE2-S",
                "color": "Trắng Ngọc",
                "frame_size": "S",
                "min_height_cm": 158,
                "max_height_cm": 169,
                "price": Decimal("12500000"),
                "stock_quantity": 10,
            },
            {
                "sku": "DEMO-ESCAPE2-M",
                "color": "Xanh Than",
                "frame_size": "M",
                "min_height_cm": 168,
                "max_height_cm": 179,
                "price": Decimal("12500000"),
                "stock_quantity": 8,
            },
        ],
    },
    {
        "category_name": "Phụ tùng & Phụ kiện",
        "name": "Mũ bảo hiểm VeloYellow Aero Safe [DEMO]",
        "slug": "mu-bao-hiem-veloyellow-aero-safe-demo",
        "brand": "VeloYellow",
        "product_type": "ACCESSORY",
        "short_description": "Mũ bảo hiểm xe đạp siêu nhẹ 240g, nhiều khe thoáng khí, chuẩn an toàn CE.",
        "description": "Phù hợp cho cả xe đạp đường trường, địa hình và đi phố. Có núm vặn điều chỉnh vòng đầu.",
        "technical_specs": {
            "frame_material": "Vỏ PC + Xốp EPS",
            "weight_g": 240,
            "head_circumference_cm": "54-60",
            "compatibility": "Tất cả dòng xe",
        },
        "base_price": Decimal("850000"),
        "warranty_months": 12,
        "is_featured": False,
        "image_url": "https://images.unsplash.com/photo-1557687790-902ede7ab58c?auto=format&fit=crop&w=800&q=80",
        "variants": [
            {
                "sku": "DEMO-HELMET-AERO-M",
                "color": "Trắng Xanh",
                "frame_size": "FreeSize (54-60cm)",
                "min_height_cm": None,
                "max_height_cm": None,
                "price": Decimal("850000"),
                "stock_quantity": 25,
            }
        ],
    },
    {
        "category_name": "Phụ tùng & Phụ kiện",
        "name": "Bộ đèn trước sau sạc USB VeloBright 800 [DEMO]",
        "slug": "bo-den-sac-usb-velobright-800-demo",
        "brand": "VeloYellow",
        "product_type": "ACCESSORY",
        "short_description": "Đèn pha 800 lumen chống nước IPX6 kèm đèn hậu cảnh báo ban đêm.",
        "description": "Lắp đặt nhanh không cần dụng cụ cho ghi-đông tròn đường kính 22.2–31.8mm.",
        "technical_specs": {
            "frame_material": "Hợp kim nhôm CNC",
            "brightness_lm": 800,
            "waterproof": "IPX6",
            "compatibility": "Ghi-đông 22.2-31.8mm",
        },
        "base_price": Decimal("650000"),
        "warranty_months": 12,
        "is_featured": False,
        "image_url": "https://images.unsplash.com/photo-1571068316344-75bc76f77890?auto=format&fit=crop&w=800&q=80",
        "variants": [
            {
                "sku": "DEMO-LIGHT-800-BLK",
                "color": "Đen",
                "frame_size": "Standard",
                "min_height_cm": None,
                "max_height_cm": None,
                "price": Decimal("650000"),
                "stock_quantity": 30,
            }
        ],
    },
    {
        "category_name": "Phụ tùng & Phụ kiện",
        "name": "Lốp xe đạp đường trường Continental Ultra Sport III 700x28c [DEMO]",
        "slug": "lop-continental-ultra-sport-3-700x28c-demo",
        "brand": "Continental",
        "product_type": "PART",
        "short_description": "Lốp road bám đường tốt, hợp chất PureGrip bền bỉ cho tập luyện đường trường.",
        "description": "Tương thích hầu hết vành xe đạp đường trường 700c sử dụng săm.",
        "technical_specs": {
            "frame_material": "Cao su PureGrip Compound",
            "wheel_size": "700x28c",
            "compatibility": "Xe đạp đường trường / đi phố vành 700c",
        },
        "base_price": Decimal("590000"),
        "warranty_months": 6,
        "is_featured": False,
        "image_url": "https://images.unsplash.com/photo-1565109692623-5e41357147d0?auto=format&fit=crop&w=800&q=80",
        "variants": [
            {
                "sku": "DEMO-TIRE-CONTI-700X28",
                "color": "Đen",
                "frame_size": "700x28c",
                "min_height_cm": None,
                "max_height_cm": None,
                "price": Decimal("590000"),
                "stock_quantity": 20,
            }
        ],
    },
]

DEMO_FAQS = [
    {
        "code": "WARRANTY_POLICY",
        "title": "Chính sách bảo hành xe đạp VeloYellow",
        "keywords": "bảo hành, bảo dưỡng, sửa chữa, khung sườn, phụ tùng",
        "answer": (
            "VeloYellow bảo hành khung sườn từ 18 đến 24 tháng (tùy dòng xe), bảo hành bộ truyền động "
            "và phanh 12 tháng đối với lỗi kỹ thuật từ nhà sản xuất. Khách hàng được miễn phí căn chỉnh "
            "phanh, đề và tra dầu xích trong 6 tháng đầu tại các cửa hàng VeloYellow."
        ),
        "sort_order": 1,
    },
    {
        "code": "RETURN_POLICY",
        "title": "Chính sách đổi trả và hoàn tiền",
        "keywords": "đổi trả, hoàn tiền, đổi size, lỗi kỹ thuật, 7 ngày",
        "answer": (
            "Khách hàng được hỗ trợ đổi sản phẩm trong vòng 7 ngày kể từ ngày nhận hàng nếu phát sinh "
            "lỗi kỹ thuật từ nhà sản xuất hoặc giao sai mẫu/cỡ khung. Sản phẩm đổi trả cần còn nguyên "
            "tem mác, chưa trầy xước và đầy đủ phụ kiện đi kèm."
        ),
        "sort_order": 2,
    },
    {
        "code": "SHIPPING_POLICY",
        "title": "Chính sách giao hàng và lắp ráp",
        "keywords": "giao hàng, vận chuyển, ship, lắp ráp, phí giao",
        "answer": (
            "VeloYellow miễn phí giao hàng và lắp ráp hoàn chỉnh trong nội thành TP.HCM và Hà Nội cho "
            "đơn hàng xe đạp từ 5.000.000đ. Đơn tỉnh được đóng thùng chuẩn 85% kèm video hướng dẫn "
            "lắp bánh trước, bàn đạp và yên xe trong 15 phút."
        ),
        "sort_order": 3,
    },
    {
        "code": "FRAME_SIZE_GUIDE",
        "title": "Hướng dẫn chọn cỡ khung theo chiều cao",
        "keywords": "cỡ khung, size xe, chiều cao, 1m6, 1m7, 1m8, chọn size",
        "answer": (
            "Tham khảo nhanh cỡ khung theo chiều cao: dưới 1m68 thường hợp size S; từ 1m67 đến 1m78 "
            "hợp size M; từ 1m76 đến 1m88 hợp size L. Mỗi dòng xe (đường trường, địa hình, đi phố) có "
            "thông số chiều cao khuyến nghị riêng theo từng phiên bản (variant)."
        ),
        "sort_order": 4,
    },
    {
        "code": "PAYMENT_METHODS",
        "title": "Phương thức thanh toán tại VeloYellow",
        "keywords": "thanh toán, trả góp, chuyển khoản, thẻ, tiền mặt, cod",
        "answer": (
            "VeloYellow hỗ trợ thanh toán tiền mặt khi nhận hàng (COD), chuyển khoản ngân hàng QR, "
            "thanh toán thẻ quốc tế qua cổng bảo mật và hỗ trợ trả góp 0% qua thẻ tín dụng cho đơn từ 3 triệu."
        ),
        "sort_order": 5,
    },
    {
        "code": "PARTS_COMPATIBILITY",
        "title": "Tư vấn chọn phụ tùng và phụ kiện tương thích",
        "keywords": "phụ tùng, phụ kiện, mũ bảo hiểm, đèn xe, lốp, tương thích",
        "answer": (
            "Khi mua xe mới, phụ kiện an toàn nên ưu tiên gồm mũ bảo hiểm chuẩn CE, đèn trước/sau "
            "sạc USB và bình nước. Với phụ tùng thay thế như lốp hay săm, cần đối chiếu đúng cỡ bánh "
            "(700c cho xe đường trường/đi phố, 27.5 hoặc 29 inch cho xe địa hình)."
        ),
        "sort_order": 6,
    },
]


def seed_demo_data(db: Session) -> dict[str, int]:
    """Seed dữ liệu demo một cách idempotent. Trả về thống kê số bản ghi đã xử lý."""
    stats = {"categories": 0, "products": 0, "variants": 0, "images": 0, "faqs": 0}
    category_map: dict[str, Category] = {}

    for cat_data in DEMO_CATEGORIES:
        cat = db.execute(
            select(Category).where(Category.name == cat_data["name"])
        ).scalar_one_or_none()
        if cat is None:
            cat = Category(
                name=cat_data["name"],
                description=cat_data["description"],
                sort_order=cat_data["sort_order"],
                is_active=True,
            )
            db.add(cat)
            db.flush()
        else:
            cat.description = cat_data["description"]
            cat.sort_order = cat_data["sort_order"]
            cat.is_active = True
        category_map[cat.name] = cat
        stats["categories"] += 1

    for prod_data in DEMO_PRODUCTS:
        cat = category_map[prod_data["category_name"]]
        product = db.execute(
            select(Product).where(Product.slug == prod_data["slug"])
        ).scalar_one_or_none()
        if product is None:
            product = Product(
                category_id=cat.id,
                name=prod_data["name"],
                slug=prod_data["slug"],
                brand=prod_data["brand"],
                product_type=prod_data["product_type"],
                short_description=prod_data["short_description"],
                description=prod_data["description"],
                technical_specs=prod_data["technical_specs"],
                base_price=prod_data["base_price"],
                warranty_months=prod_data["warranty_months"],
                is_featured=prod_data["is_featured"],
                is_active=True,
            )
            db.add(product)
            db.flush()
        else:
            product.category_id = cat.id
            product.name = prod_data["name"]
            product.brand = prod_data["brand"]
            product.product_type = prod_data["product_type"]
            product.short_description = prod_data["short_description"]
            product.description = prod_data["description"]
            product.technical_specs = prod_data["technical_specs"]
            product.base_price = prod_data["base_price"]
            product.warranty_months = prod_data["warranty_months"]
            product.is_featured = prod_data["is_featured"]
            product.is_active = True
        stats["products"] += 1

        primary_image = db.execute(
            select(ProductImage).where(
                ProductImage.product_id == product.id,
                ProductImage.is_primary.is_(True),
            )
        ).scalar_one_or_none()
        if primary_image is None:
            db.add(
                ProductImage(
                    product_id=product.id,
                    image_url=prod_data["image_url"],
                    alt_text=prod_data["name"],
                    is_primary=True,
                    sort_order=0,
                )
            )
        else:
            primary_image.image_url = prod_data["image_url"]
            primary_image.alt_text = prod_data["name"]
        stats["images"] += 1

        for var_data in prod_data["variants"]:
            variant = db.execute(
                select(ProductVariant).where(ProductVariant.sku == var_data["sku"])
            ).scalar_one_or_none()
            if variant is None:
                db.add(
                    ProductVariant(
                        product_id=product.id,
                        sku=var_data["sku"],
                        color=var_data["color"],
                        frame_size=var_data["frame_size"],
                        min_height_cm=var_data["min_height_cm"],
                        max_height_cm=var_data["max_height_cm"],
                        price=var_data["price"],
                        stock_quantity=var_data["stock_quantity"],
                        stock_reserved=0,
                        is_active=True,
                    )
                )
            else:
                variant.product_id = product.id
                variant.color = var_data["color"]
                variant.frame_size = var_data["frame_size"]
                variant.min_height_cm = var_data["min_height_cm"]
                variant.max_height_cm = var_data["max_height_cm"]
                variant.price = var_data["price"]
                variant.stock_quantity = var_data["stock_quantity"]
                variant.is_active = True
            stats["variants"] += 1

    for faq_data in DEMO_FAQS:
        faq = db.execute(
            select(ChatFaq).where(ChatFaq.code == faq_data["code"])
        ).scalar_one_or_none()
        if faq is None:
            db.add(
                ChatFaq(
                    code=faq_data["code"],
                    title=faq_data["title"],
                    keywords=faq_data["keywords"],
                    answer=faq_data["answer"],
                    sort_order=faq_data["sort_order"],
                    is_active=True,
                )
            )
        else:
            faq.title = faq_data["title"]
            faq.keywords = faq_data["keywords"]
            faq.answer = faq_data["answer"]
            faq.sort_order = faq_data["sort_order"]
            faq.is_active = True
        stats["faqs"] += 1

    db.commit()
    return stats


def main() -> None:
    db = SessionLocal()
    try:
        stats = seed_demo_data(db)
        print("Seed du lieu demo thanh cong:", stats)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

