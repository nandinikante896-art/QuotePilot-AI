"""
Configuration loader for QuotePilot AI.

Reads settings from environment variables (and optional local .env file).
Sensitive values such as LLM_API_KEY and SECRET_KEY stay strictly on the backend
and are never returned by API responses or passed to the Streamlit frontend.
"""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from dotenv import load_dotenv

# Resolve project root directory (QuotePilot AI/)
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env from project root if present (does not overwrite existing env vars)
load_dotenv(BASE_DIR / ".env")


def _to_bool(value: str | None, default: bool = False) -> bool:
    """Convert an environment variable string into a boolean safely."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv(value: str | None, default: List[str]) -> List[str]:
    """Split a comma-separated env var into a cleaned list of strings."""
    if not value:
        return default
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items or default


logger = logging.getLogger(__name__)

_raw_secret = os.getenv("SECRET_KEY", "").strip()
if not _raw_secret or _raw_secret == "replace-with-a-long-random-secret-key":
    # Generate an ephemeral runtime key in development so no static secret is hardcoded.
    # Note: tokens expire if the server restarts without a configured SECRET_KEY.
    _raw_secret = secrets.token_urlsafe(32)
    logger.warning(
        "SECRET_KEY is not set in environment; generated an ephemeral key for this process. "
        "Set SECRET_KEY in .env for persistent sessions."
    )


@dataclass(frozen=True)
class Settings:
    """Immutable application settings."""

    # Application metadata
    app_name: str = os.getenv("APP_NAME", "QuotePilot AI")
    app_env: str = os.getenv("APP_ENV", "development")
    app_version: str = os.getenv("APP_VERSION", "0.1.0-phase1")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    # Security
    secret_key: str = _raw_secret
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))

    # Local demo mode (strictly development/demo convenience)
    enable_demo_mode: bool = _to_bool(os.getenv("ENABLE_DEMO_MODE"), default=True)
    demo_user_email: str = os.getenv("DEMO_USER_EMAIL", "demo@quotepilot.local").strip().lower()
    demo_user_password: str = os.getenv("DEMO_USER_PASSWORD", "DemoPass@2026")
    demo_user_name: str = os.getenv("DEMO_USER_NAME", "Demo Estimator")

    # Database (SQLite default; swap to PostgreSQL URL without changing ORM code)
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'quotepilot.db').as_posix()}")

    # Networking & CORS
    backend_host: str = os.getenv("BACKEND_HOST", "127.0.0.1")
    backend_port: int = int(os.getenv("BACKEND_PORT", "8000"))
    cors_origins: List[str] = field(
        default_factory=lambda: _parse_csv(
            os.getenv("CORS_ORIGINS"),
            ["http://localhost:8501", "http://127.0.0.1:8501"],
        )
    )

    # Storage paths (used in Phases 3 and 6)
    max_upload_size_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
    upload_dir: str = os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads"))
    generated_quotes_dir: str = os.getenv("GENERATED_QUOTES_DIR", str(BASE_DIR / "generated_quotes"))

    # LLM configuration (backend only; NEVER exposed in API payloads)
    llm_provider: str = os.getenv("LLM_PROVIDER", "demo").strip().lower()
    llm_model: str = os.getenv("LLM_MODEL", "").strip()
    llm_api_key: str = os.getenv("LLM_API_KEY", "").strip()

    @property
    def is_llm_configured(self) -> bool:
        """Return True only if a real LLM provider and API key are configured."""
        return bool(self.llm_api_key) and self.llm_provider not in {"", "demo", "none"}

    @property
    def ai_mode_label(self) -> str:
        """Human-readable label safe to show in UI."""
        if self.is_llm_configured:
            model_suffix = f" ({self.llm_model})" if self.llm_model else ""
            return f"LLM Configured: {self.llm_provider}{model_suffix}"
        return "Demo Rule-Based Mode (No LLM API Key)"


settings = Settings()
