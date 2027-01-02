"""Service Ingestion dữ liệu tri thức cho chatbot RAG VeloYellow.

Nguồn dữ liệu:
1. `chat_faqs` đang active (mỗi FAQ 1 chunk).
2. `products` + `categories` + `product_variants` đang active (1 tài liệu/sản phẩm,
   KHÔNG đóng cứng giá/tồn kho vào nội dung chunk).
3. Tài liệu chính sách markdown trong `backend/knowledge/*.md` (cắt theo mục ~300-500 từ có chồng lấn).

CẢNH BÁO: Nếu đổi model embedding hoặc EMBEDDING_DIM, phải chạy lại ingestion toàn bộ dữ liệu.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.chat_faq import ChatFaq
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.product import Product
from app.services.embedding_service import EmbedderProtocol, get_embedding_service

DEFAULT_KNOWLEDGE_DIR = Path(__file__).resolve().parents[2] / "knowledge"


@dataclass
class ChunkCandidate:
    source_type: str
    source_id: str
    chunk_index: int
    title: str
    content: str
    chunk_metadata: dict[str, Any]
    product_id: int | None = None
    variant_id: int | None = None

    @property
    def key(self) -> tuple[str, str, int]:
        return (self.source_type, self.source_id, self.chunk_index)

    @property
    def content_hash(self) -> str:
        payload = json.dumps(
            {
                "title": self.title,
                "content": self.content,
                "metadata": self.chunk_metadata,
                "product_id": self.product_id,
                "variant_id": self.variant_id,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class IngestionReport:
    sources_read: int = 0
    chunks_total: int = 0
    created: int = 0
    updated: int = 0
    skipped: int = 0
    removed: int = 0
    errors: list[str] = field(default_factory=list)


def normalize_vietnamese_text(text: str) -> str:
    """Chuẩn hóa Unicode NFC và làm sạch khoảng trắng thừa cho văn bản tiếng Việt."""
    normalized = unicodedata.normalize("NFC", text or "")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return re.sub(r"\n{3,}", "\n\n", cleaned).strip()


def split_markdown_chunks(
    markdown_text: str,
    *,
    max_words: int = 350,
    overlap_words: int = 50,
) -> list[tuple[str, str]]:
    """Cắt tài liệu markdown theo tiêu đề mục, mỗi chunk khoảng 300-500 từ có chồng lấn."""
    normalized = normalize_vietnamese_text(markdown_text)
    if not normalized:
        return []

    sections: list[tuple[str, str]] = []
    current_title = "Chính sách VeloYellow"
    buffer: list[str] = []

    for line in normalized.splitlines():
        if line.startswith("#"):
            if buffer:
                sections.append((current_title, "\n".join(buffer).strip()))
                buffer = []
            current_title = line.lstrip("#").strip() or current_title
        else:
            buffer.append(line)
    if buffer:
        sections.append((current_title, "\n".join(buffer).strip()))

    chunks: list[tuple[str, str]] = []
    for title, body in sections:
        words = body.split()
        if not words:
            continue
        if len(words) <= max_words:
            chunks.append((title, body))
            continue
        step = max(1, max_words - overlap_words)
        for start in range(0, len(words), step):
            segment = " ".join(words[start : start + max_words])
            chunks.append((title, segment))
            if start + max_words >= len(words):
                break
    return chunks


def build_faq_candidates(db: Session) -> tuple[int, list[ChunkCandidate]]:
    faqs = (
        db.execute(
            select(ChatFaq)
            .where(ChatFaq.is_active.is_(True))
            .order_by(ChatFaq.sort_order.asc(), ChatFaq.id.asc())
        )
        .scalars()
        .all()
    )
    candidates: list[ChunkCandidate] = []
    for faq in faqs:
        title = normalize_vietnamese_text(faq.title)
        content = normalize_vietnamese_text(
            f"{faq.title}\nTừ khóa: {faq.keywords}\nNội dung: {faq.answer}"
        )
        candidates.append(
            ChunkCandidate(
                source_type="FAQ",
                source_id=faq.code,
                chunk_index=0,
                title=title,
                content=content,
                chunk_metadata={
                    "source_type": "FAQ",
                    "faq_id": faq.id,
                    "faq_code": faq.code,
                    "keywords": faq.keywords,
                },
            )
        )
    return len(faqs), candidates


def build_product_candidates(db: Session) -> tuple[int, list[ChunkCandidate]]:
    products = (
        db.execute(
            select(Product)
            .options(joinedload(Product.category), joinedload(Product.variants))
            .where(Product.is_active.is_(True))
            .order_by(Product.id.asc())
        )
        .unique()
        .scalars()
        .all()
    )
    candidates: list[ChunkCandidate] = []
    for product in products:
        active_variants = [v for v in product.variants if v.is_active]
        frame_infos: list[str] = []
        for variant in active_variants:
            parts = [p for p in [variant.frame_size, variant.color] if p]
            if variant.min_height_cm and variant.max_height_cm:
                parts.append(f"phù hợp chiều cao {variant.min_height_cm}-{variant.max_height_cm}cm")
            if parts:
                frame_infos.append(", ".join(parts))

        specs_text = ""
        if isinstance(product.technical_specs, dict) and product.technical_specs:
            specs_text = "; ".join(f"{k}: {v}" for k, v in product.technical_specs.items())

        category_name = product.category.name if product.category else ""
        lines = [
            f"Sản phẩm: {product.name}",
            f"Hãng: {product.brand} | Loại: {product.product_type} | Danh mục: {category_name}",
            f"Bảo hành: {product.warranty_months} tháng",
        ]
        if product.short_description:
            lines.append(f"Tóm tắt: {product.short_description}")
        if product.description:
            lines.append(f"Mô tả: {product.description}")
        if specs_text:
            lines.append(f"Thông số kỹ thuật: {specs_text}")
        if frame_infos:
            lines.append("Cỡ khung hiện có: " + " | ".join(frame_infos))

        content = normalize_vietnamese_text("\n".join(lines))
        candidates.append(
            ChunkCandidate(
                source_type="PRODUCT",
                source_id=str(product.id),
                chunk_index=0,
                title=normalize_vietnamese_text(product.name),
                content=content,
                product_id=product.id,
                variant_id=active_variants[0].id if len(active_variants) == 1 else None,
                chunk_metadata={
                    "source_type": "PRODUCT",
                    "product_id": product.id,
                    "category_id": product.category_id,
                    "category_name": category_name,
                    "product_type": product.product_type,
                    "brand": product.brand,
                    "slug": product.slug,
                },
            )
        )
    return len(products), candidates


def build_policy_candidates(
    knowledge_dir: Path | None = None,
) -> tuple[int, list[ChunkCandidate]]:
    target_dir = knowledge_dir or DEFAULT_KNOWLEDGE_DIR
    if not target_dir.exists():
        return 0, []

    md_files = sorted(target_dir.glob("*.md"))
    candidates: list[ChunkCandidate] = []
    for md_file in md_files:
        raw_text = md_file.read_text(encoding="utf-8")
        parts = split_markdown_chunks(raw_text)
        for idx, (title, body) in enumerate(parts):
            candidates.append(
                ChunkCandidate(
                    source_type="POLICY",
                    source_id=md_file.stem,
                    chunk_index=idx,
                    title=title,
                    content=f"{title}\n{body}",
                    chunk_metadata={
                        "source_type": "POLICY",
                        "policy_file": md_file.name,
                        "chunk_index": idx,
                    },
                )
            )
    return len(md_files), candidates


def ingest_all(
    db: Session,
    *,
    embedder: EmbedderProtocol | None = None,
    knowledge_dir: Path | None = None,
    batch_size: int = 32,
) -> IngestionReport:
    """Thực thi ingestion idempotent toàn bộ FAQ, Product và Policy markdown."""
    report = IngestionReport()
    service = embedder or get_embedding_service()

    faq_count, faq_chunks = build_faq_candidates(db)
    prod_count, prod_chunks = build_product_candidates(db)
    policy_count, policy_chunks = build_policy_candidates(knowledge_dir)

    candidates = faq_chunks + prod_chunks + policy_chunks
    report.sources_read = faq_count + prod_count + policy_count
    report.chunks_total = len(candidates)

    existing_rows = db.execute(select(KnowledgeChunk)).scalars().all()
    existing_map: dict[tuple[str, str, int], KnowledgeChunk] = {
        (row.source_type, row.source_id, row.chunk_index): row for row in existing_rows
    }

    active_keys = {c.key for c in candidates}
    to_embed: list[tuple[ChunkCandidate, KnowledgeChunk | None]] = []

    for candidate in candidates:
        existing = existing_map.get(candidate.key)
        if existing is not None and existing.content_hash == candidate.content_hash and existing.is_active:
            report.skipped += 1
            continue
        to_embed.append((candidate, existing))

    for start in range(0, len(to_embed), batch_size):
        batch = to_embed[start : start + batch_size]
        texts = [item[0].content for item in batch]
        vectors = service.embed_batch(texts, task_type="RETRIEVAL_DOCUMENT")

        for (candidate, existing), vector in zip(batch, vectors, strict=True):
            if existing is None:
                db.add(
                    KnowledgeChunk(
                        source_type=candidate.source_type,
                        source_id=candidate.source_id,
                        chunk_index=candidate.chunk_index,
                        product_id=candidate.product_id,
                        variant_id=candidate.variant_id,
                        title=candidate.title,
                        content=candidate.content,
                        chunk_metadata=candidate.chunk_metadata,
                        embedding=vector,
                        content_hash=candidate.content_hash,
                        is_active=True,
                    )
                )
                report.created += 1
            else:
                existing.product_id = candidate.product_id
                existing.variant_id = candidate.variant_id
                existing.title = candidate.title
                existing.content = candidate.content
                existing.chunk_metadata = candidate.chunk_metadata
                existing.embedding = vector
                existing.content_hash = candidate.content_hash
                existing.is_active = True
                report.updated += 1

    for key, row in existing_map.items():
        if key not in active_keys:
            db.delete(row)
            report.removed += 1

    db.commit()
    return report

