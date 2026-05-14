from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .config import get_settings
from .database import Base


settings = get_settings()
APP_SCHEMA = settings.normalized_database_schema
USERS_SCHEMA = settings.normalized_users_schema
USERS_TABLE = f"{USERS_SCHEMA}.users" if USERS_SCHEMA else "users"


def schema_args(schema_name: str | None) -> dict[str, str]:
    return {"schema": schema_name} if schema_name else {}


class User(Base):
    __tablename__ = "users"
    __table_args__ = schema_args(USERS_SCHEMA)

    id: Mapped[str] = mapped_column(
        Text,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    username: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    password: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str | None] = mapped_column(Text, nullable=True)
    full_name: Mapped[str | None] = mapped_column("full_name", Text, nullable=True)
    display_name: Mapped[str | None] = mapped_column("display_name", Text, nullable=True)
    role: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("'user'"),
        default="user",
    )
    status: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("'active'"),
        default="active",
    )
    is_active: Mapped[bool | None] = mapped_column(
        "is_active",
        Boolean,
        nullable=True,
        server_default=text("true"),
        default=True,
    )
    legacy_careset_id: Mapped[int | None] = mapped_column(
        "legacy_careset_id",
        Integer,
        nullable=True,
    )
    allowed_pages: Mapped[str | None] = mapped_column(
        "allowed_pages",
        Text,
        nullable=True,
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        "last_login",
        DateTime(timezone=False),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        "created_at",
        DateTime(timezone=False),
        nullable=False,
        default=datetime.utcnow,
        server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        "updated_at",
        DateTime(timezone=False),
        nullable=False,
        default=datetime.utcnow,
        server_default=text("now()"),
        onupdate=datetime.utcnow,
    )


class ActivityLog(Base):
    __tablename__ = "activity_logs"
    __table_args__ = schema_args(APP_SCHEMA)

    id: Mapped[str] = mapped_column(
        Text,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[str] = mapped_column(
        "user_id",
        Text,
        ForeignKey(f"{USERS_TABLE}.id"),
        nullable=False,
    )
    action: Mapped[str] = mapped_column(Text, nullable=False)
    app_id: Mapped[str | None] = mapped_column("app_id", Text, nullable=True)
    route: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(
        "duration_seconds",
        Integer,
        nullable=True,
    )
    metadata_json: Mapped[dict | list | None] = mapped_column(
        "metadata",
        JSONB,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        "created_at",
        DateTime(timezone=False),
        nullable=False,
        default=datetime.utcnow,
        server_default=text("now()"),
    )


class FeatureAccess(Base):
    __tablename__ = "feature_access"
    __table_args__ = schema_args(APP_SCHEMA)

    id: Mapped[str] = mapped_column(
        Text,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[str] = mapped_column(
        "user_id",
        Text,
        ForeignKey(f"{USERS_TABLE}.id"),
        nullable=False,
    )
    app_id: Mapped[str] = mapped_column("app_id", Text, nullable=False)
    enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    granted_at: Mapped[datetime] = mapped_column(
        "granted_at",
        DateTime(timezone=False),
        nullable=False,
        default=datetime.utcnow,
        server_default=text("now()"),
    )
    granted_by: Mapped[str | None] = mapped_column("granted_by", Text, nullable=True)


class AppConfig(Base):
    __tablename__ = "app_configs"
    __table_args__ = schema_args(APP_SCHEMA)

    app_id: Mapped[str] = mapped_column("app_id", Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    subtitle: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default=text("''"),
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default=text("''"),
    )
    use_cases: Mapped[str] = mapped_column(
        "use_cases",
        Text,
        nullable=False,
        default="",
        server_default=text("''"),
    )
    page_url: Mapped[str | None] = mapped_column("page_url", Text, nullable=True)
    datasheet_url: Mapped[str | None] = mapped_column(
        "datasheet_url",
        Text,
        nullable=True,
    )
    color: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="#2e5cbf",
        server_default=text("'#2e5cbf'"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        "updated_at",
        DateTime(timezone=False),
        nullable=False,
        default=datetime.utcnow,
        server_default=text("now()"),
        onupdate=datetime.utcnow,
    )


class SessionRecord(Base):
    __tablename__ = "session"
    __table_args__ = schema_args(APP_SCHEMA)

    sid: Mapped[str] = mapped_column(Text, primary_key=True)
    sess: Mapped[dict] = mapped_column(JSONB, nullable=False)
    expire: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
    )


class NdaSignature(Base):
    __tablename__ = "nda_signatures"
    __table_args__ = schema_args(APP_SCHEMA)

    id: Mapped[str] = mapped_column(
        Text,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[str] = mapped_column(
        "user_id",
        Text,
        ForeignKey(f"{USERS_TABLE}.id"),
        nullable=False,
        unique=True,
    )
    first_name: Mapped[str] = mapped_column("first_name", Text, nullable=False)
    last_name: Mapped[str] = mapped_column("last_name", Text, nullable=False)
    company: Mapped[str] = mapped_column(Text, nullable=False)
    street: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default=text("''"),
    )
    city: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default=text("''"),
    )
    country: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default=text("''"),
    )
    initials_page1: Mapped[str] = mapped_column("initials_page1", Text, nullable=False)
    initials_page2: Mapped[str] = mapped_column("initials_page2", Text, nullable=False)
    initials_page3: Mapped[str] = mapped_column("initials_page3", Text, nullable=False)
    initials_page4: Mapped[str] = mapped_column("initials_page4", Text, nullable=False)
    signature_text: Mapped[str] = mapped_column("signature_text", Text, nullable=False)
    nda_version: Mapped[str] = mapped_column(
        "nda_version",
        Text,
        nullable=False,
        default="2.0",
        server_default=text("'2.0'"),
    )
    signed_at: Mapped[datetime] = mapped_column(
        "signed_at",
        DateTime(timezone=False),
        nullable=False,
        default=datetime.utcnow,
        server_default=text("now()"),
    )

