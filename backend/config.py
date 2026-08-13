"""
Application settings for Intelligent Invoice Processing POC.

Provides a Pydantic v2 BaseSettings configuration object with environment
variable support and sensible defaults for local POC (SQLite + mock services).

Usage:
    from backend.config import get_settings
    settings = get_settings()
    print(settings.DATABASE_URL)
"""

from __future__ import annotations

from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application configuration settings loaded from environment variables.

    All fields include type hints and defaults matching the POC requirements.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    APP_NAME: str = Field("Invoice Processing POC", description="Application display name")
    DEBUG: bool = Field(True, description="Enable debug/reload")
    VERSION: str = Field("0.1.0", description="Application version")

    # Database
    # Use the CDS-created SQLite database for local POC (cds deploy creates db.sqlite)
    DATABASE_URL: str = Field("sqlite+aiosqlite:///./db.sqlite", description="Async SQLAlchemy DB URL (SQLite for POC)")

    # Optional external API keys - use mocks when not provided
    OPENAI_API_KEY: Optional[str] = Field(None, description="OpenAI API key (optional)")
    AWS_ACCESS_KEY: Optional[str] = Field(None, description="AWS access key (optional)")
    AWS_SECRET_KEY: Optional[str] = Field(None, description="AWS secret key (optional)")
    AWS_REGION: str = Field("us-east-1", description="AWS region (optional)")

    # Processing thresholds
    OCR_CONFIDENCE_THRESHOLD: float = Field(0.75, description="Minimum OCR confidence to accept extraction")
    MATCH_AUTO_APPROVE_THRESHOLD: float = Field(0.95, description="Score above which invoice can be auto-approved")
    MATCH_HUMAN_REVIEW_THRESHOLD: float = Field(0.70, description="Score above which suggestion is strong but needs review")
    AUTO_APPROVE_AMOUNT_LIMIT: float = Field(10000.00, description="Auto-approve amount upper limit")

    # Feature toggles
    USE_MOCK_OCR: bool = Field(True, description="Use mock OCR for POC when true")
    USE_MOCK_AI: bool = Field(True, description="Use mock AI responses for POC when true")

    # CORS / Frontend origins (comma separated in env)
    ALLOWED_ORIGINS: List[str] = Field(["http://localhost:4004", "http://localhost:3000"], description="Allowed CORS origins")

    # Misc
    LOG_LEVEL: str = Field("INFO", description="Logging level")

    def get_allowed_origins(self) -> List[str]:
        """
        Returns the list of allowed origins, normalizing values.
        """
        origins = []
        for o in self.ALLOWED_ORIGINS:
            if isinstance(o, str):
                # split comma separated if provided in a single env var
                if "," in o:
                    origins.extend([s.strip() for s in o.split(",") if s.strip()])
                else:
                    origins.append(o.strip())
            else:
                origins.append(o)
        # deduplicate preserving order
        seen = set()
        result: list[str] = []
        for v in origins:
            if v not in seen:
                seen.add(v)
                result.append(v)
        return result


# Module-level cached settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """
    Return a singleton Settings instance for the application.

    This helper ensures settings are loaded once and reused across the app.
    """
    global _settings
    if _settings is None:
        _settings = Settings()
        # Post-process ALLOWED_ORIGINS if provided as single comma-separated env var
        try:
            _settings.ALLOWED_ORIGINS = _settings.get_allowed_origins()
        except Exception:
            # Fallback to default if parsing fails
            _settings.ALLOWED_ORIGINS = ["http://localhost:4004", "http://localhost:3000"]
    return _settings