from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    APP_NAME: str = "XedapVN API"
    DEBUG: bool = True
    DATABASE_URL: str
    JWT_SECRET_KEY: str = ""
    JWT_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: str = "http://localhost:5173"
    FRONTEND_URL: str = "http://localhost:5173"
    MAILTRAP_HOST: str = "sandbox.smtp.mailtrap.io"
    MAILTRAP_PORT: int = 2525
    MAILTRAP_USER: str = ""
    MAILTRAP_PASSWORD: str = ""
    MAILTRAP_FROM_EMAIL: str = "noreply@xedapvn.local"
    MAILTRAP_FROM_NAME: str = "XedapVN"
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = ""
    FACEBOOK_CLIENT_ID: str = ""
    FACEBOOK_CLIENT_SECRET: str = ""
    FACEBOOK_REDIRECT_URI: str = ""

    # Cấu hình RAG / Embedding / LLM (mặc định Gemini; thiếu GEMINI_API_KEY sẽ chạy chế độ suy giảm)
    GEMINI_API_KEY: str = ""
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIM: int = 768
    LLM_MODEL: str = "gemini-3.5-flash-lite"
    RAG_TOP_K: int = 5
    AI_TIMEOUT_SECONDS: int = 20

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE) if ENV_FILE.exists() else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()
        ]

    @property
    def signing_key(self) -> str:
        if self.JWT_SECRET_KEY.strip():
            return self.JWT_SECRET_KEY.strip()
        if self.DEBUG:
            return "dev-only-insecure-secret-change-me"
        raise ValueError("Thiếu JWT_SECRET_KEY trong cấu hình")


settings = Settings()  # type: ignore[call-arg]
