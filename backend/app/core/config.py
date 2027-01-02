from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    APP_NAME: str = "VeloYellow API"
    DEBUG: bool = True
    DATABASE_URL: str
    CORS_ORIGINS: str = "http://localhost:5173"

    # Cấu hình RAG / Embedding / LLM (mặc định Gemini; thiếu GEMINI_API_KEY sẽ chạy chế độ suy giảm)
    GEMINI_API_KEY: str = ""
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIM: int = 768
    LLM_MODEL: str = "gemini-2.5-flash"
    RAG_TOP_K: int = 5
    AI_TIMEOUT_SECONDS: int = 20

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings() # type: ignore[call-arg]