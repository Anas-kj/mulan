"""Request and response shapes. Money is a strict integer in sen: 11.9 and "1190" are rejected."""

import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints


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
