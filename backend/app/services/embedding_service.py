"""Service chuyển văn bản thành vector embedding (mặc định Google Gemini).

LƯU Ý QUAN TRỌNG:
- Cùng một model embedding phải được dùng cho cả ingestion và câu hỏi truy xuất.
- Số chiều vector (EMBEDDING_DIM, mặc định 768) phải khớp với cột `knowledge_chunks.embedding`.
- Nếu đổi EMBEDDING_MODEL hoặc EMBEDDING_DIM, bắt buộc phải chạy lại ingestion toàn bộ dữ liệu.
"""
from __future__ import annotations

import logging
from typing import Protocol

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingServiceError(RuntimeError):
    """Lỗi chung khi gọi dịch vụ embedding."""


class EmbeddingNotConfiguredError(EmbeddingServiceError):
    """Thiếu GEMINI_API_KEY trong biến môi trường."""


class EmbeddingProviderError(EmbeddingServiceError):
    """Lỗi kết nối hoặc timeout từ provider embedding."""


class EmbedderProtocol(Protocol):
    dimension: int

    def embed_text(self, text: str, *, task_type: str = "RETRIEVAL_QUERY") -> list[float]: ...

    def embed_batch(
        self, texts: list[str], *, task_type: str = "RETRIEVAL_DOCUMENT"
    ) -> list[list[float]]: ...


class GeminiEmbeddingService:
    """Wrapper gọi Gemini Embedding API với timeout và kiểm tra số chiều."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        dimension: int | None = None,
        timeout_seconds: int | None = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else settings.GEMINI_API_KEY).strip()
        self.model = model or settings.EMBEDDING_MODEL
        self.dimension = dimension or settings.EMBEDDING_DIM
        self.timeout_seconds = timeout_seconds or settings.AI_TIMEOUT_SECONDS
        self._client = None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _get_client(self):
        if not self.is_configured:
            raise EmbeddingNotConfiguredError(
                "Chưa cấu hình GEMINI_API_KEY cho dịch vụ embedding."
            )
        if self._client is None:
            from google import genai
            from google.genai import types

            self._client = genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=self.timeout_seconds * 1000),
            )
        return self._client

    def embed_text(self, text: str, *, task_type: str = "RETRIEVAL_QUERY") -> list[float]:
        vectors = self.embed_batch([text], task_type=task_type)
        return vectors[0]

    def embed_batch(
        self, texts: list[str], *, task_type: str = "RETRIEVAL_DOCUMENT"
    ) -> list[list[float]]:
        if not texts:
            return []
        client = self._get_client()
        try:
            from google.genai import types

            response = client.models.embed_content(
                model=self.model,
                contents=texts,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=self.dimension,
                ),
            )
            embeddings = [list(item.values) for item in (response.embeddings or [])]
            if len(embeddings) != len(texts):
                raise EmbeddingProviderError(
                    f"Số vector trả về ({len(embeddings)}) không khớp số đoạn ({len(texts)})."
                )
            for vec in embeddings:
                if len(vec) != self.dimension:
                    raise EmbeddingProviderError(
                        f"Số chiều vector ({len(vec)}) không khớp cấu hình ({self.dimension})."
                    )
            return embeddings
        except EmbeddingServiceError:
            raise
        except Exception as exc:
            logger.warning("Lỗi gọi provider embedding (%s): %s", self.model, type(exc).__name__)
            raise EmbeddingProviderError(
                f"Không thể tạo vector embedding từ {self.model}."
            ) from exc


def get_embedding_service() -> GeminiEmbeddingService:
    return GeminiEmbeddingService()

