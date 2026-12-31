"""Request and response shapes. Money is a strict integer in sen: 11.9 and "1190" are rejected."""

import uuid
from datetime import datetime
from typing import Annotated, Literal
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

from app.hours import has_overlap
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


# --- Branches ---


class Period(In):
    open: Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$", examples=["11:30"])]
    close: Annotated[str, Field(pattern=r"^(([01]\d|2[0-3]):[0-5]\d|24:00)$", examples=["23:30"])]

    @model_validator(mode="after")
    def _not_empty(self):
        if self.open == self.close:
            raise ValueError("open and close must differ; for a full day use 00:00 to 24:00")
        return self


Periods = Annotated[list[Period], Field(max_length=6)]


class OpeningHours(In):
    """Shop-local times. A close earlier than the open runs past midnight. No periods means closed."""

    mon: Periods = []
    tue: Periods = []
    wed: Periods = []
    thu: Periods = []
    fri: Periods = []
    sat: Periods = []
    sun: Periods = []

    @model_validator(mode="after")
    def _no_overlap(self):
        if has_overlap(self.model_dump()):
            raise ValueError("opening periods must not overlap")
        return self


Latitude = Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False)]
Longitude = Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False)]


class BranchCreate(In):
    name: Name
    address: text(500, min_length=0) = ""
    latitude: Latitude | None = None
    longitude: Longitude | None = None
    opening_hours: OpeningHours = OpeningHours()

    @model_validator(mode="after")
    def _both_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("give both latitude and longitude, or neither")
        return self


class BranchUpdate(In):
    name: Name = None
    address: text(500, min_length=0) = None
    latitude: Latitude | None = None
    longitude: Longitude | None = None

    @model_validator(mode="after")
    def _both_coordinates(self):
        if ("latitude" in self.model_fields_set) != ("longitude" in self.model_fields_set) or (
            (self.latitude is None) != (self.longitude is None)
        ):
            raise ValueError("change latitude and longitude together")
        return self


class OrdersPausedIn(In):
    orders_paused: Annotated[bool, Field(strict=True)]


class BranchOut(Out):
    id: uuid.UUID
    name: str
    address: str
    latitude: float | None
    longitude: float | None
    opening_hours: OpeningHours
    orders_paused: bool


# --- Menu ---

MAX_SEN = 10_000_000  # RM 100,000: catches typing mistakes and keeps sums well inside a Postgres integer
Price = Annotated[int, Field(strict=True, ge=0, le=MAX_SEN)]
PriceDelta = Annotated[int, Field(strict=True, ge=-MAX_SEN, le=MAX_SEN)]
Description = text(1000, min_length=0)


class OrderIn(In):
    """Every id in the list being sorted, in the new order."""

    ids: Annotated[list[uuid.UUID], Field(max_length=1000)]


class CategoryCreate(In):
    name: Name


class CategoryUpdate(In):
    name: Name = None


class CategoryOut(Out):
    id: uuid.UUID
    name: str
    sort_order: int


class ProductCreate(In):
    category_id: uuid.UUID
    name: Name
    description: Description = ""
    image_url: Url | None = None
    base_price_sen: Price


class ProductUpdate(In):
    category_id: uuid.UUID = None
    name: Name = None
    description: Description = None
    image_url: Url | None = None
    base_price_sen: Price = None


class ProductOut(Out):
    id: uuid.UUID
    category_id: uuid.UUID
    name: str
    description: str
    image_url: str | None
    base_price_sen: int
    sort_order: int
    archived_at: datetime | None
    option_group_ids: list[uuid.UUID]


class ProductOptionGroupsIn(In):
    """The product's full list of groups, in display order. Leaving a group out detaches it."""

    option_group_ids: Annotated[list[uuid.UUID], Field(max_length=50)]


class OptionCreate(In):
    name: Name
    price_delta_sen: PriceDelta = 0


class OptionUpdate(In):
    name: Name = None
    price_delta_sen: PriceDelta = None


class OptionOut(Out):
    id: uuid.UUID
    name: str
    price_delta_sen: int


SelectCount = Annotated[int, Field(strict=True, ge=0, le=100)]


class OptionGroupCreate(In):
    name: Name
    min_select: SelectCount
    max_select: Annotated[SelectCount, Field(ge=1)]
    options: Annotated[list[OptionCreate], Field(min_length=1, max_length=100)]


class OptionGroupUpdate(In):
    name: Name = None
    min_select: SelectCount = None
    max_select: Annotated[SelectCount, Field(ge=1)] = None


class OptionGroupOut(Out):
    id: uuid.UUID
    name: str
    min_select: int
    max_select: int
    sort_order: int
    options: list[OptionOut]


class BranchPriceIn(In):
    """null removes the override and goes back to the base price."""

    price_override_sen: Price | None


class SoldOutIn(In):
    sold_out: Annotated[bool, Field(strict=True)]


class BranchProductOut(Out):
    product_id: uuid.UUID
    category_id: uuid.UUID
    name: str
    base_price_sen: int
    price_override_sen: int | None
    price_sen: int
    sold_out: bool


# --- Public menu. Listed field by field: anything added here is visible to the world. ---


class PublicShop(Out):
    name: str
    slug: str
    logo_url: str | None
    cover_url: str | None
    brand_color: str | None
    timezone: str


class PublicBranch(Out):
    id: uuid.UUID
    name: str
    address: str
    latitude: float | None
    longitude: float | None
    opening_hours: OpeningHours
    is_open: bool
    orders_paused: bool
    accepting_orders: bool


class PublicOptionGroup(Out):
    id: uuid.UUID
    name: str
    min_select: int
    max_select: int
    options: list[OptionOut]


class PublicProduct(Out):
    id: uuid.UUID
    name: str
    description: str
    image_url: str | None
    price_sen: int
    sold_out: bool
    option_groups: list[PublicOptionGroup]


class PublicCategory(Out):
    id: uuid.UUID
    name: str
    products: list[PublicProduct]


class PublicMenu(Out):
    shop: PublicShop
    branch: PublicBranch | None
    categories: list[PublicCategory]
