from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Application ────────────────────────────────────────────
    APP_ENV: str = "development"
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 8000

    # ── Model ──────────────────────────────────────────────────
    BASE_MODEL_NAME: str = "Qwen/Qwen2.5-7B-Instruct"
    BASE_MODEL_PATH: str = "./models/base"
    BASE_MODEL_3B_NAME: str = "Qwen/Qwen2.5-3B-Instruct"
    BASE_MODEL_3B_PATH: str = "./models/base_3b"
    ACTIVE_MODEL: str = "base"  # "base" | "base_3b"

    # ── RAG ────────────────────────────────────────────────────
    CHROMA_DB_PATH: str = "./data/vectordb"
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    RAG_TOP_K: int = 5
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 64

    # ── Currency ───────────────────────────────────────────────
    BASE_CURRENCY: str = "TWD"
    FOREX_API_URL: str = "https://api.frankfurter.app"

    # ── Data ───────────────────────────────────────────────────
    DATA_PATH: str = "./data"
    NEWS_MAX_ARTICLES: int = 20

    # ── Database ───────────────────────────────────────────────
    DB_PATH: str = "./data/finsage.db"

    @field_validator("ACTIVE_MODEL")
    @classmethod
    def validate_active_model(cls, v: str) -> str:
        assert v in ("base", "base_3b"), "ACTIVE_MODEL must be 'base' or 'base_3b'"
        return v

    def ensure_dirs(self) -> None:
        for path in [
            self.DATA_PATH,
            self.CHROMA_DB_PATH,
            self.BASE_MODEL_PATH,
            self.BASE_MODEL_3B_PATH,
            "./data/raw",
            "./data/processed",
            "./logs",
        ]:
            Path(path).mkdir(parents=True, exist_ok=True)


settings = Settings()
