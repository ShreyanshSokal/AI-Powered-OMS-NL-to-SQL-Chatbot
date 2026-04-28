from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI-Powered OMS NL-to-SQL Chatbot"
    app_version: str = "1.0.0"

    read_replica_database_url: str = Field(
        default="postgresql+psycopg://oms_readonly:CHANGE_ME@localhost:5432/oms_read_replica"
    )
    database_statement_timeout_ms: int = 5000
    query_row_limit: int = 500

    llm_provider: str = "heuristic"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"

    app_timezone: str = "Asia/Calcutta"
    rate_limit_per_minute: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
