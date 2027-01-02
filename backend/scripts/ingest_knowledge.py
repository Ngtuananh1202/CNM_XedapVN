"""Script chạy thủ công ingestion dữ liệu tri thức vào bảng knowledge_chunks.

Chạy từ thư mục backend/:
    python -m scripts.ingest_knowledge
"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal  # noqa: E402
from app.services.embedding_service import EmbeddingServiceError  # noqa: E402
from app.services.ingestion_service import ingest_all  # noqa: E402


def main() -> None:
    db = SessionLocal()
    try:
        report = ingest_all(db)
        print(
            "Ingestion hoan tat:",
            {
                "sources_read": report.sources_read,
                "chunks_total": report.chunks_total,
                "created": report.created,
                "updated": report.updated,
                "skipped": report.skipped,
                "removed": report.removed,
                "errors": report.errors,
            },
        )
    except EmbeddingServiceError as exc:
        db.rollback()
        print(f"Loi dich vu embedding: {exc}")
        raise SystemExit(1) from exc
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

