"""create careapp tables

Revision ID: 20260415_0001
Revises:
Create Date: 2026-04-15 13:00:00
"""

from __future__ import annotations

import os

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20260415_0001"
down_revision = None
branch_labels = None
depends_on = None


def env_schema(name: str, default: str) -> str | None:
    value = os.getenv(name, default)
    return None if value == "public" else value


APP_SCHEMA = env_schema("DATABASE_SCHEMA", "apphub")
USERS_SCHEMA = env_schema("USERS_SCHEMA", "shared")
USERS_TABLE = f"{USERS_SCHEMA}.users" if USERS_SCHEMA else "users"


def quoted(identifier: str) -> str:
    return f'"{identifier}"'


def table_exists(bind, table_name: str, schema: str | None) -> bool:
    return sa.inspect(bind).has_table(table_name, schema=schema)


def upgrade() -> None:
    bind = op.get_bind()

    if bind.dialect.name == "postgresql":
        bind.execute(sa.text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))

    for schema_name in [USERS_SCHEMA, APP_SCHEMA]:
        if schema_name:
            bind.execute(sa.text(f"CREATE SCHEMA IF NOT EXISTS {quoted(schema_name)}"))

    if not table_exists(bind, "users", USERS_SCHEMA):
        op.create_table(
            "users",
            sa.Column("id", sa.Text(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
            sa.Column("username", sa.Text(), nullable=False, unique=True),
            sa.Column("password", sa.Text(), nullable=False),
            sa.Column("email", sa.Text(), nullable=True),
            sa.Column("full_name", sa.Text(), nullable=True),
            sa.Column("display_name", sa.Text(), nullable=True),
            sa.Column("role", sa.Text(), nullable=False, server_default=sa.text("'user'")),
            sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'active'")),
            sa.Column("is_active", sa.Boolean(), nullable=True, server_default=sa.text("true")),
            sa.Column("legacy_careset_id", sa.Integer(), nullable=True),
            sa.Column("allowed_pages", sa.Text(), nullable=True),
            sa.Column("last_login", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
            schema=USERS_SCHEMA,
        )

    if not table_exists(bind, "activity_logs", APP_SCHEMA):
        op.create_table(
            "activity_logs",
            sa.Column("id", sa.Text(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
            sa.Column("user_id", sa.Text(), sa.ForeignKey(f"{USERS_TABLE}.id"), nullable=False),
            sa.Column("action", sa.Text(), nullable=False),
            sa.Column("app_id", sa.Text(), nullable=True),
            sa.Column("route", sa.Text(), nullable=True),
            sa.Column("duration_seconds", sa.Integer(), nullable=True),
            sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
            schema=APP_SCHEMA,
        )

    if not table_exists(bind, "feature_access", APP_SCHEMA):
        op.create_table(
            "feature_access",
            sa.Column("id", sa.Text(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
            sa.Column("user_id", sa.Text(), sa.ForeignKey(f"{USERS_TABLE}.id"), nullable=False),
            sa.Column("app_id", sa.Text(), nullable=False),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("granted_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
            sa.Column("granted_by", sa.Text(), nullable=True),
            schema=APP_SCHEMA,
        )

    if not table_exists(bind, "app_configs", APP_SCHEMA):
        op.create_table(
            "app_configs",
            sa.Column("app_id", sa.Text(), primary_key=True),
            sa.Column("name", sa.Text(), nullable=False),
            sa.Column("subtitle", sa.Text(), nullable=False, server_default=sa.text("''")),
            sa.Column("description", sa.Text(), nullable=False, server_default=sa.text("''")),
            sa.Column("use_cases", sa.Text(), nullable=False, server_default=sa.text("''")),
            sa.Column("page_url", sa.Text(), nullable=True),
            sa.Column("datasheet_url", sa.Text(), nullable=True),
            sa.Column("color", sa.Text(), nullable=False, server_default=sa.text("'#2e5cbf'")),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
            schema=APP_SCHEMA,
        )

    if not table_exists(bind, "session", APP_SCHEMA):
        op.create_table(
            "session",
            sa.Column("sid", sa.Text(), primary_key=True),
            sa.Column("sess", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
            sa.Column("expire", sa.DateTime(), nullable=False),
            schema=APP_SCHEMA,
        )

    if not table_exists(bind, "nda_signatures", APP_SCHEMA):
        op.create_table(
            "nda_signatures",
            sa.Column("id", sa.Text(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
            sa.Column("user_id", sa.Text(), sa.ForeignKey(f"{USERS_TABLE}.id"), nullable=False, unique=True),
            sa.Column("first_name", sa.Text(), nullable=False),
            sa.Column("last_name", sa.Text(), nullable=False),
            sa.Column("company", sa.Text(), nullable=False),
            sa.Column("street", sa.Text(), nullable=False, server_default=sa.text("''")),
            sa.Column("city", sa.Text(), nullable=False, server_default=sa.text("''")),
            sa.Column("country", sa.Text(), nullable=False, server_default=sa.text("''")),
            sa.Column("initials_page1", sa.Text(), nullable=False),
            sa.Column("initials_page2", sa.Text(), nullable=False),
            sa.Column("initials_page3", sa.Text(), nullable=False),
            sa.Column("initials_page4", sa.Text(), nullable=False),
            sa.Column("signature_text", sa.Text(), nullable=False),
            sa.Column("nda_version", sa.Text(), nullable=False, server_default=sa.text("'2.0'")),
            sa.Column("signed_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
            schema=APP_SCHEMA,
        )


def downgrade() -> None:
    bind = op.get_bind()

    for table_name in ["nda_signatures", "session", "app_configs", "feature_access", "activity_logs"]:
        if table_exists(bind, table_name, APP_SCHEMA):
            op.drop_table(table_name, schema=APP_SCHEMA)

    if table_exists(bind, "users", USERS_SCHEMA):
        op.drop_table("users", schema=USERS_SCHEMA)
