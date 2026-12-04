from pathlib import Path
from typing import List, Union

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ROOT_DIR = BACKEND_DIR.parent


def _resolve_sqlite_url(url: str) -> str:
    for prefix in ("sqlite+aiosqlite:///", "sqlite:///"):
        if url.startswith(prefix):
            raw_path = url[len(prefix) :]
            if raw_path.startswith("./") or raw_path.startswith(".\\"):
                raw_path = raw_path[2:]
            p = Path(raw_path)
            if not p.is_absolute():
                abs_path = (BACKEND_DIR / p).resolve().as_posix()
                return f"{prefix}{abs_path}"
            return f"{prefix}{p.as_posix()}"
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(
            str(ROOT_DIR / ".env"),
            str(BACKEND_DIR / ".env"),
            ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    PROJECT_NAME: str = "SmartStock AI"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = Field(min_length=32, repr=False)
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"

    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            if isinstance(v, str):
                import json

                try:
                    return json.loads(v)
                except Exception:
                    return ["http://localhost:3000"]
            return v
        return ["http://localhost:3000"]

    # Database
    DATABASE_URL: str = Field(default="sqlite+aiosqlite:///./smartstock_dev.db")
    DATABASE_URL_SYNC: str = Field(default="sqlite:///./smartstock_dev.db")

    @field_validator("DATABASE_URL", "DATABASE_URL_SYNC", mode="after")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        return _resolve_sqlite_url(v)

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Market Data Provider & Live Data Integration
    MARKET_DATA_PROVIDER: str = "upstox"
    MARKET_DATA_USAGE: str = "private"
    MARKET_HEARTBEAT_SECONDS: int = Field(default=20, ge=15, le=30)
    UPSTOX_ACCESS_TOKEN: str = Field(default="", repr=False)
    # Application user UUID allowed to consume personal streaming. Never a broker ID.
    UPSTOX_PERSONAL_USER_ID: str = ""
    PREDICTION_ARTIFACT_DIR: str = ""
    PREDICTION_MAX_AGE_DAYS: int = Field(default=30, ge=1, le=365)
    FINBERT_MODEL_PATH: str = ""
    FINBERT_REVISION: str = ""
    FINBERT_EVALUATION_PATH: str = ""
    FINBERT_PRIVATE_USE_APPROVED: bool = False
    TRUEDATA_USERNAME: str = ""
    TRUEDATA_PASSWORD: str = ""
    TRUEDATA_URL: str = "https://history.truedata.in"
    TRUEDATA_WS_URL: str = "wss://ws.truedata.in"
    TRUEDATA_PORT: int = 8082

    # Optional OpenAI-compatible model for the conversational stock assistant
    AI_API_KEY: str = Field(default="", repr=False)
    AI_BASE_URL: str = "https://api.openai.com/v1"
    AI_MODEL: str = "gpt-4o-mini"
    MARKETAUX_API_KEY: str = Field(default="", repr=False)
    FMP_API_KEY: str = Field(default="", repr=False)

    # Email / SMTP Configuration
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAILS_FROM_EMAIL: str = "noreply@smartstock.com"

    # Security & Tokens
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Default Wallet Configuration
    DEFAULT_VIRTUAL_BALANCE_PAISE: int = 50000  # ₹500.00

    @model_validator(mode="after")
    def validate_production_security(self):
        if self.ENVIRONMENT.lower() == "production":
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production")
            if len(self.SECRET_KEY) < 32 or self.SECRET_KEY.startswith(
                ("development-", "change-this")
            ):
                raise ValueError("Set a strong, unique SECRET_KEY in production")
        return self


settings = Settings()
