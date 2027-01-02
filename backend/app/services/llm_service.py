"""Service gọi LLM sinh câu trả lời cho chatbot RAG (mặc định Google Gemini)."""
from __future__ import annotations

import logging
from typing import Protocol

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMServiceError(RuntimeError):
    """Lỗi chung khi gọi dịch vụ LLM."""


class LLMNotConfiguredError(LLMServiceError):
    """Thiếu GEMINI_API_KEY trong biến môi trường."""


class LLMProviderError(LLMServiceError):
    """Lỗi kết nối hoặc timeout từ provider LLM."""


class LLMProtocol(Protocol):
    def generate_answer(self, *, system_instruction: str, user_prompt: str) -> str: ...


class GeminiLLMService:
    """Wrapper gọi Gemini GenerateContent API với timeout và system instruction."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: int | None = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else settings.GEMINI_API_KEY).strip()
        self.model = model or settings.LLM_MODEL
        self.timeout_seconds = timeout_seconds or settings.AI_TIMEOUT_SECONDS
        self._client = None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _get_client(self):
        if not self.is_configured:
            raise LLMNotConfiguredError("Chưa cấu hình GEMINI_API_KEY cho dịch vụ LLM.")
        if self._client is None:
            from google import genai
            from google.genai import types

            self._client = genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=self.timeout_seconds * 1000),
            )
        return self._client

    def generate_answer(self, *, system_instruction: str, user_prompt: str) -> str:
        client = self._get_client()
        from google.genai import types

        candidate_models = [self.model]
        if self.model == "gemini-2.5-flash":
            candidate_models.append("gemini-3.5-flash-lite")

        last_exc: Exception | None = None
        for idx, model_name in enumerate(candidate_models):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=0.3,
                    ),
                )
                text = (response.text or "").strip()
                if not text:
                    raise LLMProviderError("LLM trả về nội dung rỗng.")
                return text
            except LLMServiceError:
                raise
            except Exception as exc:
                last_exc = exc
                err_msg = str(exc)
                is_deprecated_404 = "404" in err_msg or "NOT_FOUND" in err_msg
                if is_deprecated_404 and idx + 1 < len(candidate_models):
                    logger.warning(
                        "Model %s trả về 404 NOT_FOUND, tự động chuyển sang %s.",
                        model_name,
                        candidate_models[idx + 1],
                    )
                    continue
                logger.warning(
                    "Lỗi gọi provider LLM (%s): %s - %s",
                    model_name,
                    type(exc).__name__,
                    err_msg[:200],
                )
                raise LLMProviderError(
                    f"Không thể sinh câu trả lời từ {model_name}."
                ) from exc

        raise LLMProviderError(f"Không thể sinh câu trả lời từ {self.model}.") from last_exc


def get_llm_service() -> GeminiLLMService:
    return GeminiLLMService()

