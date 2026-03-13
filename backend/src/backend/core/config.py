from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, computed_field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _default_database_url() -> str:
    data_dir = Path(__file__).resolve().parents[3] / ".data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{data_dir / 'crm_ai.db'}"


def _default_checkpointer_path() -> str:
    data_dir = Path(__file__).resolve().parents[3] / ".data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return str(data_dir / "workflow_checkpoints.sqlite")


LOCAL_FRONTEND_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]


def _default_frontend_origins() -> list[str]:
    return LOCAL_FRONTEND_ORIGINS.copy()


def expand_frontend_origins(origins: list[str], *, app_env: str) -> list[str]:
    deduped = list(dict.fromkeys(origins))
    if app_env != "production":
        for origin in LOCAL_FRONTEND_ORIGINS:
            if origin not in deduped:
                deduped.append(origin)
    return deduped


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        env_prefix="CRM_AI_",
        extra="ignore",
    )

    app_name: str = "Call-to-CRM AI Assistant API"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = True
    host: str = "127.0.0.1"
    port: int = 8000
    database_url: str = Field(default_factory=_default_database_url)
    workflow_checkpointer_path: str = Field(default_factory=_default_checkpointer_path)
    frontend_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=_default_frontend_origins
    )
    trusted_hosts: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["localhost", "127.0.0.1"]
    )
    allow_docs_in_production: bool = False
    database_echo: bool = False
    transcript_max_chars: int = 20_000
    file_upload_max_bytes: int = 100_000
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4.1-mini"
    openai_timeout_seconds: float = 30.0
    openai_extraction_max_output_tokens: int = 900
    openai_artifact_max_output_tokens: int = 700
    openai_extraction_temperature: float | None = None
    openai_artifact_temperature: float | None = None
    openai_extraction_reasoning_effort: Literal["low", "medium"] = "medium"
    openai_artifact_reasoning_effort: Literal["low", "medium"] = "low"
    langsmith_api_key: SecretStr | None = None
    langsmith_project: str = "call-to-crm-ai-assistant"
    workflow_write_limit_per_minute: int = 30
    use_mock_llm_when_no_api_key: bool = True

    @field_validator("frontend_origins", "trusted_hosts", mode="before")
    @classmethod
    def split_csv_values(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, list):
            return value
        return [item.strip() for item in value.split(",") if item.strip()]

    @field_validator(
        "openai_timeout_seconds",
        mode="after",
    )
    @classmethod
    def validate_openai_timeout(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("OpenAI timeout must be greater than zero.")
        return value

    @field_validator(
        "openai_extraction_max_output_tokens",
        "openai_artifact_max_output_tokens",
        mode="after",
    )
    @classmethod
    def validate_openai_max_output_tokens(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("OpenAI max output tokens must be greater than zero.")
        return value

    @field_validator(
        "openai_extraction_temperature",
        "openai_artifact_temperature",
        mode="before",
    )
    @classmethod
    def normalize_empty_openai_temperature(cls, value: float | str | None) -> float | None:
        if value in {"", None}:
            return None
        if isinstance(value, float):
            return value
        if isinstance(value, str):
            return float(value)
        return None

    @field_validator(
        "openai_extraction_temperature",
        "openai_artifact_temperature",
        mode="after",
    )
    @classmethod
    def validate_openai_temperature(cls, value: float | None) -> float | None:
        if value is None:
            return None
        if not 0.0 <= value <= 2.0:
            raise ValueError("OpenAI temperature must be between 0.0 and 2.0.")
        return value

    @computed_field
    @property
    def docs_enabled(self) -> bool:
        return self.app_env != "production" or self.allow_docs_in_production

    @computed_field
    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
