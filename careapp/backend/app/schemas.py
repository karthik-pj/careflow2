from typing import Any

from pydantic import BaseModel, Field, field_validator


def parse_optional_int(value: int | str | None) -> int | None:
    if value in (None, ""):
        return None
    if isinstance(value, int):
        return value
    return int(value)


class LoginInput(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class AdminUserCreateInput(BaseModel):
    username: str | None = None
    password: str | None = None
    email: str | None = None
    fullName: str | None = None
    displayName: str | None = None
    role: str | None = None
    status: str | None = None
    legacyCaresetId: int | str | None = None
    allowedPages: str | None = None

    @field_validator("legacyCaresetId", mode="before")
    @classmethod
    def _coerce_legacy_id(cls, value: int | str | None) -> int | None:
        return parse_optional_int(value)


class AdminUserUpdateInput(BaseModel):
    username: str | None = None
    email: str | None = None
    fullName: str | None = None
    displayName: str | None = None
    role: str | None = None
    status: str | None = None
    legacyCaresetId: int | str | None = None
    allowedPages: str | None = None

    @field_validator("legacyCaresetId", mode="before")
    @classmethod
    def _coerce_legacy_id(cls, value: int | str | None) -> int | None:
        return parse_optional_int(value)


class PasswordUpdateInput(BaseModel):
    password: str | None = None


class ActivityInput(BaseModel):
    action: str | None = None
    appId: str | None = None
    route: str | None = None
    durationSeconds: int | None = None
    metadata: Any = None


class FeatureAccessInput(BaseModel):
    appId: str | None = None
    enabled: bool | None = True


class UpdateAppConfigInput(BaseModel):
    name: str | None = None
    subtitle: str | None = None
    description: str | None = None
    useCases: str | None = None
    pageUrl: str | None = None
    datasheetUrl: str | None = None
    color: str | None = None


class NdaSignInput(BaseModel):
    firstName: str = Field(min_length=1)
    lastName: str = Field(min_length=1)
    company: str = Field(min_length=1)
    street: str = Field(min_length=1)
    city: str = Field(min_length=1)
    country: str = Field(min_length=1)
    initialsPage1: str = Field(min_length=1)
    initialsPage2: str = Field(min_length=1)
    initialsPage3: str = Field(min_length=1)
    initialsPage4: str = Field(min_length=1)
    signatureText: str = Field(min_length=2)
