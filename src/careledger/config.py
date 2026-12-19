"""Runtime settings for CareLedger (supports both GCP BigQuery/Vertex and local dev)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Gemini / ADK
    google_api_key: str = ""
    google_genai_use_vertexai: bool = False
    google_cloud_project: str = ""
    google_cloud_location: str = "us-central1"
    gemini_model: str = "gemini-3.5-flash-lite"

    # Data Backend
    data_backend: Literal["auto", "bigquery", "local"] = "auto"
    bigquery_project: str = ""
    bigquery_dataset: str = "careledger"
    local_db_path: str = "data/careledger.db"

    # Server
    host: str = "0.0.0.0"
    port: int = 8080

    @property
    def resolved_local_db_path(self) -> Path:
        p = Path(self.local_db_path)
        return p if p.is_absolute() else PROJECT_ROOT / p

    @property
    def resolved_bq_project(self) -> str:
        return self.bigquery_project or self.google_cloud_project

    @property
    def llm_configured(self) -> bool:
        if self.google_genai_use_vertexai and self.google_cloud_project:
            return True
        return bool(
            self.google_api_key
            and self.google_api_key.strip()
            and not self.google_api_key.startswith("your-")
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
