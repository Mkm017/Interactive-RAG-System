from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="Production RAG Platform")
    app_version: str = Field(default="1.0.0")

    environment: str = Field(default="development")
    debug: bool = Field(default=True)

    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)

    log_level: str = Field(default="INFO")

    gemini_api_key: str = Field(default="")

    qdrant_path: str = Field(default="data/vectordb")
    qdrant_url: str | None = Field(default=None)
    collection_name: str = Field(default="rag_platform")

    embedding_model: str = Field(default="models/gemini-embedding-001")

    llm_model: str = Field(default="gemini-2.0-flash")
    llm_max_tokens: int = Field(default=2048)
    llm_temperature: float = Field(default=0.3)

    parent_chunk_size: int = Field(default=1200)
    child_chunk_size: int = Field(default=300)
    child_overlap: int = Field(default=50)

    default_top_k: int = Field(default=20)
    default_final_k: int = Field(default=5)
    vector_weight: float = Field(default=0.7)
    bm25_weight: float = Field(default=0.3)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()