from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CareApp"
    environment: str = Field(default="development", alias="ENVIRONMENT")
    database_url: str = Field(alias="DATABASE_URL")
    database_schema: str = Field(default="apphub", alias="DATABASE_SCHEMA")
    users_schema: str = Field(default="shared", alias="USERS_SCHEMA")
    port: int = Field(default=8000, alias="PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    session_secret: str = Field(default="careflow-secret-key", alias="SESSION_SECRET")
    session_cookie_name: str = Field(default="careapp.sid", alias="SESSION_COOKIE_NAME")
    session_max_age_seconds: int = Field(default=86400, alias="SESSION_MAX_AGE_SECONDS")
    session_cookie_secure: bool = Field(default=False, alias="SESSION_COOKIE_SECURE")
    session_cookie_samesite: str = Field(default="lax", alias="SESSION_COOKIE_SAMESITE")

    sso_jwt_secret: str | None = Field(default=None, alias="SSO_JWT_SECRET")
    auto_seed_on_startup: bool = Field(default=True, alias="AUTO_SEED_ON_STARTUP")
    seed_overwrite_defaults: bool = Field(default=False, alias="SEED_OVERWRITE_DEFAULTS")

    frontend_dist_dir: Path = Field(
        default=Path(__file__).resolve().parents[2] / "frontend" / "dist",
        alias="FRONTEND_DIST_DIR",
    )

    @property
    def normalized_database_schema(self) -> str | None:
        return None if self.database_schema == "public" else self.database_schema

    @property
    def normalized_users_schema(self) -> str | None:
        return None if self.users_schema == "public" else self.users_schema

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return self.database_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
