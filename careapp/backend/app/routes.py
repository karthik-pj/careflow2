import secrets
from datetime import datetime, timedelta
from json import JSONDecodeError
from typing import Any

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_db
from .models import SessionRecord, User
from .repositories import DatabaseStorage
from .schemas import (
    ActivityInput,
    AdminUserCreateInput,
    AdminUserUpdateInput,
    FeatureAccessInput,
    LoginInput,
    NdaSignInput,
    PasswordUpdateInput,
    UpdateAppConfigInput,
)
from .security import compare_password, hash_password
from .serializers import (
    serialize_activity_log,
    serialize_app_config,
    serialize_auth_user,
    serialize_feature_access,
    serialize_nda_signature,
    serialize_user,
)


router = APIRouter()
settings = get_settings()


def get_storage(db: Session = Depends(get_db)) -> DatabaseStorage:
    return DatabaseStorage(db)


async def read_json_body(request: Request) -> dict[str, Any]:
    try:
        body = await request.json()
        return body if isinstance(body, dict) else {}
    except (JSONDecodeError, ValueError):
        return {}


async def validate_body(
    request: Request,
    model: type[BaseModel],
    invalid_message: str,
) -> BaseModel:
    body = await read_json_body(request)
    try:
        return model.model_validate(body)
    except ValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"message": invalid_message, "errors": exc.errors()},
        ) from exc


def session_payload_for(user_id: str, expires_at: datetime) -> dict:
    return {
        "cookie": {
            "originalMaxAge": settings.session_max_age_seconds * 1000,
            "expires": expires_at.isoformat(),
            "secure": settings.session_cookie_secure,
            "httpOnly": True,
            "path": "/",
            "sameSite": settings.session_cookie_samesite,
        },
        "userId": user_id,
    }


def load_session(request: Request, db: Session) -> dict | None:
    cached = getattr(request.state, "_careapp_session", None)
    if cached is not None:
        return cached

    sid = request.cookies.get(settings.session_cookie_name)
    if not sid:
        request.state._careapp_session = None
        return None

    record = db.get(SessionRecord, sid)
    if not record:
        request.state._careapp_session = None
        return None

    if record.expire <= datetime.utcnow():
        db.delete(record)
        db.commit()
        request.state._careapp_session = None
        return None

    session = {"sid": sid, "record": record, "data": record.sess or {}}
    request.state._careapp_session = session
    return session


def set_login_session(response: Response, db: Session, user_id: str) -> None:
    sid = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(seconds=settings.session_max_age_seconds)
    record = SessionRecord(
        sid=sid,
        sess=session_payload_for(user_id, expires_at),
        expire=expires_at,
    )
    db.add(record)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=sid,
        max_age=settings.session_max_age_seconds,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
        path="/",
    )


def destroy_login_session(request: Request, response: Response, db: Session) -> None:
    sid = request.cookies.get(settings.session_cookie_name)
    if sid:
        record = db.get(SessionRecord, sid)
        if record:
            db.delete(record)
            db.commit()
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
    )


def raise_json(status_code: int, message: str, *, errors: Any = None) -> None:
    payload: dict[str, Any] = {"message": message}
    if errors is not None:
        payload["errors"] = errors
    raise HTTPException(status_code=status_code, detail=payload)


def require_auth(request: Request, db: Session, storage: DatabaseStorage) -> User:
    session = load_session(request, db)
    user_id = session["data"].get("userId") if session else None
    if not user_id:
        raise HTTPException(status_code=401, detail={"message": "Not authenticated"})
    user = storage.get_user(str(user_id))
    if not user:
        raise HTTPException(status_code=401, detail={"message": "User not found"})
    return user


def require_admin_user(request: Request, db: Session, storage: DatabaseStorage) -> User:
    user = require_auth(request, db, storage)
    if user.role != "admin":
        raise HTTPException(status_code=403, detail={"message": "Admin access required"})
    return user


@router.post("/api/auth/login")
async def login(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    parsed = await validate_body(request, LoginInput, "Invalid email or password format")
    payload = parsed.model_dump()
    identifier = payload["username"].strip()
    if not identifier:
        raise_json(400, "Invalid email or password format")

    user = storage.get_user_by_username(identifier)

    if not user:
        raise_json(401, "Invalid credentials")
    if user.status != "active":
        raise_json(403, "Account is inactive")
    if not compare_password(payload["password"], user.password):
        raise_json(401, "Invalid credentials")

    user.last_login_at = datetime.utcnow()
    storage.create_activity_log(user_id=user.id, action="login", route="/")

    response = JSONResponse(serialize_auth_user(user))
    set_login_session(response, db, user.id)
    db.commit()
    return response


@router.post("/api/auth/register")
async def register(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    parsed = await validate_body(request, LoginInput, "Invalid email or password format")
    payload = parsed.model_dump()
    username = payload["username"].strip()
    if not username:
        raise_json(400, "Invalid email or password format")

    existing = storage.get_user_by_username(username)
    if existing:
        raise_json(409, "User already exists")

    user = storage.create_user(
        username=username,
        password=hash_password(payload["password"]),
    )
    response = JSONResponse(serialize_auth_user(user))
    set_login_session(response, db, user.id)
    db.commit()
    return response


@router.get("/api/auth/me")
async def auth_me(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    user = require_auth(request, db, storage)
    return serialize_auth_user(user)


@router.post("/api/auth/logout")
async def logout(request: Request, db: Session = Depends(get_db)):
    payload = JSONResponse({"message": "Logged out"})
    destroy_login_session(request, payload, db)
    return payload


@router.get("/api/auth/sso-token")
async def auth_sso_token(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    user = require_auth(request, db, storage)
    if not settings.sso_jwt_secret:
        raise_json(500, "SSO configuration error")

    token = jwt.encode(
        {
            "sub": user.id,
            "username": user.username,
            "role": user.role,
            "allowed_pages": user.allowed_pages,
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(seconds=60),
        },
        settings.sso_jwt_secret,
        algorithm="HS256",
    )
    return {"token": token}


@router.post("/api/activity")
async def create_activity(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    user = require_auth(request, db, storage)
    body = await read_json_body(request)
    parsed = ActivityInput.model_validate(body)

    if not parsed.action:
        raise_json(400, "action is required")

    log = storage.create_activity_log(
        user_id=user.id,
        action=parsed.action,
        app_id=parsed.appId or None,
        route=parsed.route or None,
        duration_seconds=parsed.durationSeconds if parsed.durationSeconds is not None else None,
        metadata_json=parsed.metadata,
    )
    db.commit()
    return serialize_activity_log(log)


@router.get("/api/admin/users")
async def list_admin_users(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    return [serialize_user(user) for user in storage.list_users()]


@router.post("/api/admin/users")
async def create_admin_user(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    body = await read_json_body(request)
    parsed = AdminUserCreateInput.model_validate(body)
    username = (parsed.username or "").strip()

    if not username or not parsed.password:
        raise_json(400, "Username and password are required")
    if storage.get_user_by_username(username):
        raise_json(409, "User already exists")

    user = storage.create_user(
        username=username,
        password=hash_password(parsed.password),
        email=parsed.email or None,
        full_name=parsed.fullName or None,
        display_name=parsed.displayName or None,
        role=parsed.role or "user",
        status=parsed.status or "active",
        is_active=(parsed.status or "active") == "active",
        legacy_careset_id=parsed.legacyCaresetId,
        allowed_pages=parsed.allowedPages or None,
    )
    db.commit()
    return serialize_user(user)


@router.patch("/api/admin/users/{user_id}")
async def update_admin_user(user_id: str, request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    body = await read_json_body(request)
    parsed = AdminUserUpdateInput.model_validate(body)

    update_data: dict[str, Any] = {}
    if "username" in body:
        username = (parsed.username or "").strip()
        if not username:
            raise_json(400, "Username is required")
        existing = storage.get_user_by_username(username)
        if existing and existing.id != user_id:
            raise_json(409, "User already exists")
        update_data["username"] = username
    if "email" in body:
        update_data["email"] = parsed.email
    if "fullName" in body:
        update_data["full_name"] = parsed.fullName
    if "displayName" in body:
        update_data["display_name"] = parsed.displayName
    if "role" in body:
        update_data["role"] = parsed.role
    if "status" in body:
        update_data["status"] = parsed.status
        update_data["is_active"] = parsed.status == "active" if parsed.status is not None else None
    if "legacyCaresetId" in body:
        update_data["legacy_careset_id"] = parsed.legacyCaresetId
    if "allowedPages" in body:
        update_data["allowed_pages"] = parsed.allowedPages

    user = storage.update_user(user_id, **update_data)
    if not user:
        raise_json(404, "User not found")

    db.commit()
    return serialize_user(user)


@router.patch("/api/admin/users/{user_id}/password")
async def update_admin_user_password(user_id: str, request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    body = await read_json_body(request)
    parsed = PasswordUpdateInput.model_validate(body)

    if not parsed.password or len(parsed.password) < 6:
        raise_json(400, "Password must be at least 6 characters")

    user = storage.update_user(user_id, password=hash_password(parsed.password))
    if not user:
        raise_json(404, "User not found")

    db.commit()
    return {"message": "Password updated"}


@router.delete("/api/admin/users/{user_id}")
async def delete_admin_user(user_id: str, request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    admin = require_admin_user(request, db, storage)
    if user_id == admin.id:
        raise_json(400, "Cannot delete your own account")

    try:
        deleted = storage.delete_user(user_id)
        if not deleted:
            raise_json(404, "User not found")
        db.commit()
    except IntegrityError:
        db.rollback()
        raise_json(409, "Cannot delete user because it is still referenced by another record")
    return {"message": "User deleted"}


@router.get("/api/admin/activity")
async def get_admin_activity(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    rows = storage.get_all_activity_logs(500)
    return [serialize_activity_log(log, username) for log, username in rows]


@router.get("/api/admin/users/{user_id}/activity")
async def get_admin_user_activity(user_id: str, request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    return [serialize_activity_log(log) for log in storage.get_activity_logs_for_user(user_id, 200)]


@router.get("/api/admin/users/{user_id}/stats")
async def get_admin_user_stats(user_id: str, request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    return storage.get_activity_stats(user_id)


@router.get("/api/admin/users/{user_id}/features")
async def get_admin_user_features(user_id: str, request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    return [serialize_feature_access(item) for item in storage.get_feature_access_for_user(user_id)]


@router.post("/api/admin/users/{user_id}/features")
async def set_admin_user_features(user_id: str, request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    admin = require_admin_user(request, db, storage)
    body = await read_json_body(request)
    parsed = FeatureAccessInput.model_validate(body)

    if not parsed.appId:
        raise_json(400, "appId is required")

    feature = storage.set_feature_access(
        user_id=user_id,
        app_id=parsed.appId,
        enabled=parsed.enabled is not False,
        granted_by=admin.id,
    )
    db.commit()
    return serialize_feature_access(feature)


@router.get("/api/features")
async def get_user_features(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    user = require_auth(request, db, storage)
    return [serialize_feature_access(item) for item in storage.get_feature_access_for_user(user.id)]


@router.get("/api/apps")
async def list_apps(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_auth(request, db, storage)
    return [serialize_app_config(config) for config in storage.list_app_configs()]


@router.get("/api/apps/{app_id}")
async def get_app(app_id: str, request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_auth(request, db, storage)
    config = storage.get_app_config(app_id)
    if not config:
        raise_json(404, "App not found")
    return serialize_app_config(config)


@router.get("/api/admin/apps")
async def list_admin_apps(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    return [serialize_app_config(config) for config in storage.list_app_configs()]


@router.patch("/api/admin/apps/{app_id}")
async def update_admin_app(app_id: str, request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    require_admin_user(request, db, storage)
    body = await read_json_body(request)
    try:
        parsed = UpdateAppConfigInput.model_validate(body)
    except ValidationError as exc:
        raise_json(400, "Invalid data", errors=exc.errors())

    config = storage.upsert_app_config(
        app_id,
        name=parsed.name,
        subtitle=parsed.subtitle,
        description=parsed.description,
        use_cases=parsed.useCases,
        page_url=parsed.pageUrl,
        datasheet_url=parsed.datasheetUrl,
        color=parsed.color,
    )
    db.commit()
    return serialize_app_config(config)


@router.get("/api/nda/status")
async def get_nda_status(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    user = require_auth(request, db, storage)
    if user.role in {"admin", "operator"}:
        return {"signed": True, "isAdmin": user.role == "admin"}

    signature = storage.get_nda_signature(user.id)
    is_demo = user.username == "demo"

    if signature:
        return {
            "signed": True,
            "isAdmin": False,
            "signature": serialize_nda_signature(signature),
        }

    if is_demo:
        return {
            "signed": True,
            "isAdmin": False,
            "signature": {
                "firstName": "Demo",
                "lastName": "User",
                "company": "CareFlow Demo",
                "street": "Main St",
                "city": "Berlin",
                "country": "Germany",
                "signatureText": "Demo User",
                "initialsPage1": "DU",
                "initialsPage2": "DU",
                "initialsPage3": "DU",
                "initialsPage4": "DU",
                "ndaVersion": "2.0",
                "signedAt": datetime.utcnow(),
            },
        }

    return {"signed": False, "isAdmin": False, "signature": None}


@router.post("/api/nda/sign")
async def sign_nda(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    user = require_auth(request, db, storage)
    existing = storage.get_nda_signature(user.id)
    if existing:
        raise_json(409, "NDA already signed")

    parsed = await validate_body(request, NdaSignInput, "Invalid data")
    signature = storage.create_nda_signature(
        user_id=user.id,
        first_name=parsed.firstName,
        last_name=parsed.lastName,
        company=parsed.company,
        street=parsed.street,
        city=parsed.city,
        country=parsed.country,
        initials_page1=parsed.initialsPage1,
        initials_page2=parsed.initialsPage2,
        initials_page3=parsed.initialsPage3,
        initials_page4=parsed.initialsPage4,
        signature_text=parsed.signatureText,
        nda_version="2.0",
    )

    storage.create_activity_log(
        user_id=user.id,
        action="nda_signed",
        route="/nda",
        metadata_json={
            "ndaVersion": "2.0",
            "firstName": parsed.firstName,
            "lastName": parsed.lastName,
            "company": parsed.company,
            "city": parsed.city,
            "country": parsed.country,
            "signedAt": signature.signed_at.isoformat(),
        },
    )
    db.commit()
    return {"signed": True, "signature": serialize_nda_signature(signature)}


@router.post("/api/nda/download-log")
async def log_nda_download(request: Request, db: Session = Depends(get_db), storage: DatabaseStorage = Depends(get_storage)):
    user = require_auth(request, db, storage)
    signature = storage.get_nda_signature(user.id)
    if not signature:
        raise_json(400, "NDA not signed")

    storage.create_activity_log(
        user_id=user.id,
        action="nda_downloaded",
        route="/nda",
        metadata_json={
            "ndaVersion": signature.nda_version,
            "downloadedAt": datetime.utcnow().isoformat(),
            "signerName": f"{signature.first_name} {signature.last_name}",
            "company": signature.company,
        },
    )
    db.commit()
    return {"logged": True}
