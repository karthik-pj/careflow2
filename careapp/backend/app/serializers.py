from .models import ActivityLog, AppConfig, FeatureAccess, NdaSignature, User


def serialize_user(user: User, *, include_password: bool = False) -> dict:
    payload = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "fullName": user.full_name,
        "displayName": user.display_name,
        "role": user.role,
        "status": user.status,
        "isActive": user.is_active,
        "legacyCaresetId": user.legacy_careset_id,
        "allowedPages": user.allowed_pages,
        "lastLoginAt": user.last_login_at,
        "createdAt": user.created_at,
        "updatedAt": user.updated_at,
    }
    if include_password:
        payload["password"] = user.password
    return payload


def serialize_auth_user(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "displayName": user.display_name,
    }


def serialize_activity_log(log: ActivityLog, username: str | None = None) -> dict:
    payload = {
        "id": log.id,
        "userId": log.user_id,
        "action": log.action,
        "appId": log.app_id,
        "route": log.route,
        "durationSeconds": log.duration_seconds,
        "metadata": log.metadata_json,
        "createdAt": log.created_at,
    }
    if username is not None:
        payload["username"] = username
    return payload


def serialize_feature_access(feature: FeatureAccess) -> dict:
    return {
        "id": feature.id,
        "userId": feature.user_id,
        "appId": feature.app_id,
        "enabled": feature.enabled,
        "grantedAt": feature.granted_at,
        "grantedBy": feature.granted_by,
    }


def serialize_app_config(config: AppConfig) -> dict:
    return {
        "appId": config.app_id,
        "name": config.name,
        "subtitle": config.subtitle,
        "description": config.description,
        "useCases": config.use_cases,
        "pageUrl": config.page_url,
        "datasheetUrl": config.datasheet_url,
        "color": config.color,
        "updatedAt": config.updated_at,
    }


def serialize_nda_signature(signature: NdaSignature) -> dict:
    return {
        "id": signature.id,
        "userId": signature.user_id,
        "firstName": signature.first_name,
        "lastName": signature.last_name,
        "company": signature.company,
        "street": signature.street,
        "city": signature.city,
        "country": signature.country,
        "initialsPage1": signature.initials_page1,
        "initialsPage2": signature.initials_page2,
        "initialsPage3": signature.initials_page3,
        "initialsPage4": signature.initials_page4,
        "signatureText": signature.signature_text,
        "ndaVersion": signature.nda_version,
        "signedAt": signature.signed_at,
    }
