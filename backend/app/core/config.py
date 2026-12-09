from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, ValidationInfo, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Aprova.ia API"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "staging", "production"] = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite:///./aprovaia.db"
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    frontend_base_url: str = "http://localhost:5173"
    terms_version: str = "1.0"
    privacy_version: str = "1.0"

    session_cookie_name: str = "aprovaia_session"
    session_cookie_domain: str | None = None
    session_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    session_cookie_secure: bool | None = None
    session_ttl_days: int = Field(default=14, ge=1, le=90)
    rate_limit_enabled: bool = True

    email_backend: Literal["console", "smtp"] = "console"
    email_from: str = "Aprova.ia <nao-responda@localhost>"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_starttls: bool = True

    grading_provider: Literal["disabled", "groq"] = "disabled"
    groq_api_key: SecretStr | None = None
    grading_model: str = "openai/gpt-oss-20b"
    grading_max_workers: int = Field(default=5, ge=1, le=5)
    grading_limit_per_hour: int = Field(default=5, ge=1)
    grading_limit_per_day: int = Field(default=20, ge=1)
    grading_price_input_per_mtok: float | None = Field(default=None, ge=0)
    grading_price_output_per_mtok: float | None = Field(default=None, ge=0)

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("cors_origins")
    @classmethod
    def reject_wildcard_in_non_local_environments(
        cls, value: list[str], info: ValidationInfo
    ) -> list[str]:
        environment = info.data.get("environment")
        if environment in {"staging", "production"} and "*" in value:
            raise ValueError("CORS wildcard is not allowed in staging or production")
        return value

    @property
    def is_deployed(self) -> bool:
        return self.environment in {"staging", "production"}

    @property
    def cookie_secure(self) -> bool:
        if self.session_cookie_secure is not None:
            return self.session_cookie_secure
        return self.is_deployed

    @model_validator(mode="after")
    def validate_grading_settings(self) -> "Settings":
        if self.grading_provider == "groq" and not self.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when GRADING_PROVIDER=groq")
        return self

    @model_validator(mode="after")
    def validate_auth_settings(self) -> "Settings":
        if self.session_cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("SESSION_COOKIE_SAMESITE=none requires a secure cookie")
        if self.is_deployed:
            if not self.cookie_secure:
                raise ValueError("Session cookie must be secure in staging or production")
            if self.email_backend != "smtp" or not self.smtp_host:
                raise ValueError("EMAIL_BACKEND=smtp with SMTP_HOST is required when deployed")
            if not self.frontend_base_url.startswith("https://"):
                raise ValueError("FRONTEND_BASE_URL must use https when deployed")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
