"""Request and response shapes. Money is a strict integer in sen: 11.9 and "1190" are rejected."""

import uuid
from datetime import datetime
from typing import Annotated, Literal
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.models import Role


def _no_nul(value: str) -> str:
    if "\x00" in value:
        raise ValueError("must not contain null characters")
    return value


def text(max_length: int, min_length: int = 1):
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length),
        AfterValidator(_no_nul),
    ]


Name = text(120)


class In(BaseModel):
    """Requests reject unknown fields, so a stray shop_id or price is an error, not silently ignored.

    In *Update models a field typed `X = None` (not `X | None`) may be left out but not set to null.
    """

    model_config = ConfigDict(extra="forbid")


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Auth ---

Email = Annotated[EmailStr, Field(max_length=320), AfterValidator(str.lower)]


class RegisterIn(In):
    email: Email
    name: Name
    password: Annotated[str, Field(min_length=8, max_length=128)]


class LoginIn(In):
    email: Email
    password: Annotated[str, Field(max_length=128)]


class RefreshIn(In):
    refresh_token: Annotated[str, Field(max_length=200)]


class TokensOut(Out):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserOut(Out):
    id: uuid.UUID
    email: str
    name: str


class MyShopOut(Out):
    shop_id: uuid.UUID
    shop_name: str
    shop_slug: str
    role: str


class MeOut(UserOut):
    shops: list[MyShopOut]


# --- Shops ---

Url = Annotated[text(2048), Field(pattern=r"^https?://\S+$")]
Slug = Annotated[str, Field(min_length=3, max_length=60, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
Color = Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
PaymentMethod = Literal["counter"]


def _known_timezone(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("unknown timezone")
    return value


Timezone = Annotated[str, Field(max_length=64), AfterValidator(_known_timezone)]


class ShopCreate(In):
    name: Name
    slug: Slug
    logo_url: Url | None = None
    cover_url: Url | None = None
    brand_color: Color | None = None
    payment_method: PaymentMethod = "counter"
    timezone: Timezone = "Asia/Kuala_Lumpur"


class ShopUpdate(In):
    name: Name = None
    slug: Slug = None
    logo_url: Url | None = None
    cover_url: Url | None = None
    brand_color: Color | None = None
    payment_method: PaymentMethod = None
    timezone: Timezone = None


class ShopOut(Out):
    id: uuid.UUID
    name: str
    slug: str
    logo_url: str | None
    cover_url: str | None
    brand_color: str | None
    status: str
    payment_method: str
    timezone: str
    created_at: datetime


# --- Staff ---


class StaffAdd(In):
    email: Email
    role: Role


class StaffUpdate(In):
    role: Role


class StaffOut(Out):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    email: str
    role: Role
