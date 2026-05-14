from datetime import datetime

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from .config import get_settings
from .models import ActivityLog, AppConfig, FeatureAccess, NdaSignature, SessionRecord, User


settings = get_settings()
USERS_SCHEMA = settings.normalized_users_schema or "public"


class DatabaseStorage:
    def __init__(self, db: Session):
        self.db = db

    def get_user(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def get_user_by_username(self, identifier: str) -> User | None:
        statement = select(User).where(
            (User.username == identifier) | (User.email == identifier)
        )
        return self.db.execute(statement).scalar_one_or_none()

    def create_user(self, **values) -> User:
        user = User(**values)
        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)
        return user

    def update_user(self, user_id: str, **values) -> User | None:
        user = self.get_user(user_id)
        if not user:
            return None
        for key, value in values.items():
            setattr(user, key, value)
        user.updated_at = datetime.utcnow()
        self.db.flush()
        self.db.refresh(user)
        return user

    def delete_user(self, user_id: str) -> bool:
        user = self.get_user(user_id)
        if not user:
            return False

        self._delete_external_session_rows(user_id)
        self.db.query(FeatureAccess).filter(FeatureAccess.user_id == user_id).delete(synchronize_session=False)
        self.db.query(ActivityLog).filter(ActivityLog.user_id == user_id).delete(synchronize_session=False)
        self.db.query(NdaSignature).filter(NdaSignature.user_id == user_id).delete(synchronize_session=False)
        self.db.query(SessionRecord).filter(
            SessionRecord.sess["userId"].as_string() == user_id
        ).delete(synchronize_session=False)
        self.db.delete(user)
        return True

    def _delete_external_session_rows(self, user_id: str) -> None:
        session_tables = self.db.execute(
            text(
                """
                SELECT
                  nsp.nspname AS schema_name,
                  rel.relname AS table_name,
                  att.attname AS column_name
                FROM pg_constraint con
                JOIN pg_class rel ON rel.oid = con.conrelid
                JOIN pg_namespace nsp ON nsp.oid = rel.relnamespace
                JOIN pg_class frel ON frel.oid = con.confrelid
                JOIN pg_namespace fnsp ON fnsp.oid = frel.relnamespace
                JOIN unnest(con.conkey) WITH ORDINALITY AS cols(attnum, ord) ON true
                JOIN pg_attribute att ON att.attrelid = rel.oid AND att.attnum = cols.attnum
                WHERE con.contype = 'f'
                  AND fnsp.nspname = :users_schema
                  AND frel.relname = 'users'
                  AND rel.relname = 'user_sessions'
                """
            ),
            {"users_schema": USERS_SCHEMA},
        ).all()

        for schema_name, table_name, column_name in session_tables:
            self.db.execute(
                text(
                    f'DELETE FROM "{schema_name}"."{table_name}" WHERE "{column_name}" = :user_id'
                ),
                {"user_id": user_id},
            )

    def list_users(self) -> list[User]:
        statement = select(User).order_by(User.created_at.desc())
        return list(self.db.execute(statement).scalars().all())

    def create_activity_log(self, **values) -> ActivityLog:
        log = ActivityLog(**values)
        self.db.add(log)
        self.db.flush()
        self.db.refresh(log)
        return log

    def get_activity_logs_for_user(self, user_id: str, limit: int = 100) -> list[ActivityLog]:
        statement = (
            select(ActivityLog)
            .where(ActivityLog.user_id == user_id)
            .order_by(ActivityLog.created_at.desc())
            .limit(limit)
        )
        return list(self.db.execute(statement).scalars().all())

    def get_all_activity_logs(self, limit: int = 200) -> list[tuple[ActivityLog, str | None]]:
        statement = (
            select(ActivityLog, User.username)
            .join(User, ActivityLog.user_id == User.id, isouter=True)
            .order_by(ActivityLog.created_at.desc())
            .limit(limit)
        )
        return list(self.db.execute(statement).all())

    def get_activity_stats(self, user_id: str) -> dict:
        total_sessions = self.db.execute(
            select(func.count())
            .select_from(ActivityLog)
            .where((ActivityLog.user_id == user_id) & (ActivityLog.action == "login"))
        ).scalar_one()

        total_duration = self.db.execute(
            select(func.coalesce(func.sum(ActivityLog.duration_seconds), 0))
            .where(ActivityLog.user_id == user_id)
        ).scalar_one()

        apps_used_rows = self.db.execute(
            select(ActivityLog.app_id)
            .where((ActivityLog.user_id == user_id) & (ActivityLog.app_id.is_not(None)))
            .group_by(ActivityLog.app_id)
        ).all()

        return {
            "totalSessions": int(total_sessions or 0),
            "totalDuration": int(total_duration or 0),
            "appsUsed": [row[0] for row in apps_used_rows if row[0]],
        }

    def get_feature_access_for_user(self, user_id: str) -> list[FeatureAccess]:
        statement = select(FeatureAccess).where(FeatureAccess.user_id == user_id)
        return list(self.db.execute(statement).scalars().all())

    def set_feature_access(self, *, user_id: str, app_id: str, enabled: bool, granted_by: str) -> FeatureAccess:
        statement = select(FeatureAccess).where(
            (FeatureAccess.user_id == user_id) & (FeatureAccess.app_id == app_id)
        )
        feature = self.db.execute(statement).scalar_one_or_none()
        if feature:
            feature.enabled = enabled
            feature.granted_by = granted_by
            feature.granted_at = datetime.utcnow()
            self.db.flush()
            self.db.refresh(feature)
            return feature

        feature = FeatureAccess(
            user_id=user_id,
            app_id=app_id,
            enabled=enabled,
            granted_by=granted_by,
        )
        self.db.add(feature)
        self.db.flush()
        self.db.refresh(feature)
        return feature

    def list_app_configs(self) -> list[AppConfig]:
        statement = select(AppConfig).order_by(AppConfig.app_id.asc())
        return list(self.db.execute(statement).scalars().all())

    def get_app_config(self, app_id: str) -> AppConfig | None:
        return self.db.get(AppConfig, app_id)

    def upsert_app_config(self, app_id: str, **values) -> AppConfig:
        config = self.get_app_config(app_id)
        if config:
            for key, value in values.items():
                if value is not None or key in {"page_url", "datasheet_url"}:
                    setattr(config, key, value)
            config.updated_at = datetime.utcnow()
            self.db.flush()
            self.db.refresh(config)
            return config

        config = AppConfig(
            app_id=app_id,
            name=values.get("name") or app_id,
            subtitle=values.get("subtitle") or "",
            description=values.get("description") or "",
            use_cases=values.get("use_cases") or "",
            page_url=values.get("page_url"),
            datasheet_url=values.get("datasheet_url"),
            color=values.get("color") or "#2e5cbf",
        )
        self.db.add(config)
        self.db.flush()
        self.db.refresh(config)
        return config

    def get_nda_signature(self, user_id: str) -> NdaSignature | None:
        statement = select(NdaSignature).where(NdaSignature.user_id == user_id)
        return self.db.execute(statement).scalar_one_or_none()

    def create_nda_signature(self, **values) -> NdaSignature:
        signature = NdaSignature(**values)
        self.db.add(signature)
        self.db.flush()
        self.db.refresh(signature)
        return signature
