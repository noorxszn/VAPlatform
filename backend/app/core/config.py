"""
Application configuration.

All configuration is sourced from environment variables (see .env.example).
No secrets are hardcoded. This module is intentionally the single source of
truth for runtime configuration so it's easy to audit what the app depends on.
"""
from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    APP_NAME: str = "VAPlatform"
    ENVIRONMENT: str = Field(default="development")  # development | staging | production
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # --- Security / Auth ---
    SECRET_KEY: str = Field(..., description="JWT signing key, must be set via env var")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # --- Database ---
    DATABASE_URL: str = Field(..., description="postgresql+asyncpg://user:pass@host:port/db")

    # --- Redis / Celery ---
    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/2"

    # --- CORS ---
    CORS_ORIGINS: List[str] = ["http://localhost:5173"]

    # --- Rate limiting ---
    RATE_LIMIT_PER_MINUTE: int = 60

    # --- Scan safety constraints ---
    SCAN_JOB_TIMEOUT_SECONDS: int = 900
    ALLOW_UNLISTED_TARGETS: bool = False  # must stay False; allowlist is mandatory

    # --- ZAP baseline scanning (only used if the `zap` compose profile is
    # enabled; driven over its REST API, see services/zap_client.py) ---
    ZAP_API_URL: str = "http://zap:8080"

    # --- Enrichment sources (public, no key required for NVD 2.0 basic tier;
    # an API key raises rate limits considerably) ---
    NVD_API_KEY: str = ""
    NVD_BASE_URL: str = "https://services.nvd.nist.gov/rest/json/cves/2.0"
    CISA_KEV_URL: str = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
    EPSS_BASE_URL: str = "https://api.first.org/data/v1/epss"
    ENRICHMENT_CACHE_TTL_SECONDS: int = 60 * 60 * 12  # 12h

    # --- File / evidence storage ---
    EVIDENCE_STORAGE_DIR: str = "/data/evidence"
    ARTIFACT_STORAGE_DIR: str = "/data/artifacts"
    MAX_UPLOAD_SIZE_MB: int = 200

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def split_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
