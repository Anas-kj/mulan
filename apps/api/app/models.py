"""Every table.

Tenant safety: each shop-owned table has UNIQUE (shop_id, id), and references between
shop-owned tables use composite foreign keys that include shop_id. Postgres therefore
rejects a row that points at another shop's row, whatever the application does.
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Role(StrEnum):
    owner = "owner"
    manager = "manager"
    cashier = "cashier"


class ShopStatus(StrEnum):
    active = "active"
    suspended = "suspended"


class OrderStatus(StrEnum):
    pending = "pending"
    accepted = "accepted"
    preparing = "preparing"
    ready = "ready"
    completed = "completed"
    cancelled = "cancelled"


class PaymentStatus(StrEnum):
    unpaid = "unpaid"
    paid = "paid"
    refunded = "refunded"


def one_of(column: str, values: type[StrEnum]) -> CheckConstraint:
    allowed = ", ".join(f"'{v.value}'" for v in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=f"{column}_valid")


def tenant_key() -> UniqueConstraint:
    """The target that other shop-owned tables' composite foreign keys point at."""
    return UniqueConstraint("shop_id", "id")


def same_shop_fk(column: str, table: str, ondelete: str = "RESTRICT") -> ForeignKeyConstraint:
    return ForeignKeyConstraint(["shop_id", column], [f"{table}.shop_id", f"{table}.id"], ondelete=ondelete)


def utcnow() -> datetime:
    return datetime.now(UTC)


class HasId:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


class HasCreatedAt:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )


class ShopOwned:
    shop_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shops.id", ondelete="RESTRICT"), index=True)


class User(HasId, HasCreatedAt, Base):
    __tablename__ = "users"
    __table_args__ = (Index("uq_users_email_lower", text("lower(email)"), unique=True),)

    email: Mapped[str] = mapped_column(String(320))
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))


class RefreshToken(HasId, HasCreatedAt, Base):
    """One row per issued refresh token. Tokens from the same login share a family."""

    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    family_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Shop(HasId, HasCreatedAt, Base):
    __tablename__ = "shops"
    __table_args__ = (
        one_of("status", ShopStatus),
        CheckConstraint("slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="slug_format"),
    )

    name: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    logo_url: Mapped[str | None] = mapped_column(String(2048))
    cover_url: Mapped[str | None] = mapped_column(String(2048))
    brand_color: Mapped[str | None] = mapped_column(String(7))
    status: Mapped[str] = mapped_column(String(20), default="active", server_default="active")
    payment_method: Mapped[str] = mapped_column(String(20), default="counter", server_default="counter")
    timezone: Mapped[str] = mapped_column(
        String(64), default="Asia/Kuala_Lumpur", server_default="Asia/Kuala_Lumpur"
    )


class Membership(HasId, HasCreatedAt, ShopOwned, Base):
    __tablename__ = "memberships"
    __table_args__ = (UniqueConstraint("shop_id", "user_id"), one_of("role", Role))

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    role: Mapped[str] = mapped_column(String(20))


class Branch(HasId, HasCreatedAt, ShopOwned, Base):
    __tablename__ = "branches"
    __table_args__ = (
        tenant_key(),
        CheckConstraint("latitude BETWEEN -90 AND 90", name="latitude_range"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="longitude_range"),
        CheckConstraint("(latitude IS NULL) = (longitude IS NULL)", name="coordinates_together"),
    )

    name: Mapped[str] = mapped_column(String(120))
    address: Mapped[str] = mapped_column(String(500), default="", server_default="")
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    # {"mon": [{"open": "11:30", "close": "23:30"}], ...} in the shop's timezone.
    opening_hours: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    orders_paused: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


class Category(HasId, HasCreatedAt, ShopOwned, Base):
    __tablename__ = "categories"
    __table_args__ = (tenant_key(),)

    name: Mapped[str] = mapped_column(String(120))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class Product(HasId, HasCreatedAt, ShopOwned, Base):
    __tablename__ = "products"
    __table_args__ = (
        tenant_key(),
        same_shop_fk("category_id", "categories"),
        CheckConstraint("base_price_sen >= 0", name="base_price_not_negative"),
        Index("ix_products_shop_id_category_id", "shop_id", "category_id"),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    image_url: Mapped[str | None] = mapped_column(String(2048))
    base_price_sen: Mapped[int] = mapped_column(Integer)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class OptionGroup(HasId, HasCreatedAt, ShopOwned, Base):
    __tablename__ = "option_groups"
    __table_args__ = (
        tenant_key(),
        CheckConstraint("min_select >= 0 AND max_select >= 1 AND min_select <= max_select", name="select_range"),
    )

    name: Mapped[str] = mapped_column(String(120))
    min_select: Mapped[int] = mapped_column(Integer)
    max_select: Mapped[int] = mapped_column(Integer)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class Option(HasId, HasCreatedAt, ShopOwned, Base):
    __tablename__ = "options"
    __table_args__ = (
        tenant_key(),
        same_shop_fk("option_group_id", "option_groups", ondelete="CASCADE"),
        Index("ix_options_shop_id_option_group_id", "shop_id", "option_group_id"),
    )

    option_group_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    name: Mapped[str] = mapped_column(String(120))
    price_delta_sen: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class ProductOptionGroup(ShopOwned, Base):
    __tablename__ = "product_option_groups"
    __table_args__ = (
        same_shop_fk("product_id", "products"),
        same_shop_fk("option_group_id", "option_groups"),
        Index("ix_product_option_groups_shop_id_option_group_id", "shop_id", "option_group_id"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    option_group_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class BranchProduct(ShopOwned, Base):
    """A branch's exceptions. No row means base price and available."""

    __tablename__ = "branch_products"
    __table_args__ = (
        same_shop_fk("branch_id", "branches", ondelete="CASCADE"),
        same_shop_fk("product_id", "products"),
        CheckConstraint("price_override_sen >= 0", name="price_override_not_negative"),
        Index("ix_branch_products_shop_id_product_id", "shop_id", "product_id"),
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    product_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    price_override_sen: Mapped[int | None] = mapped_column(Integer)
    sold_out: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


class Order(HasId, HasCreatedAt, ShopOwned, Base):
    """Schema only in this phase: no endpoint reads or writes orders."""

    __tablename__ = "orders"
    __table_args__ = (
        tenant_key(),
        same_shop_fk("branch_id", "branches"),
        one_of("status", OrderStatus),
        one_of("payment_status", PaymentStatus),
        CheckConstraint("total_sen >= 0", name="total_not_negative"),
        Index("ix_orders_shop_id_branch_id_created_at", "shop_id", "branch_id", "created_at"),
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    payment_status: Mapped[str] = mapped_column(String(20), default="unpaid", server_default="unpaid")
    total_sen: Mapped[int] = mapped_column(Integer)


class OrderItem(HasId, ShopOwned, Base):
    """Name, options and unit price are copies, so later menu edits never change past orders."""

    __tablename__ = "order_items"
    __table_args__ = (
        same_shop_fk("order_id", "orders", ondelete="CASCADE"),
        same_shop_fk("product_id", "products"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price_sen >= 0", name="unit_price_not_negative"),
        Index("ix_order_items_shop_id_order_id", "shop_id", "order_id"),
        Index("ix_order_items_shop_id_product_id", "shop_id", "product_id"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    product_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    product_name: Mapped[str] = mapped_column(String(120))
    # [{"group": "...", "option": "...", "price_delta_sen": 0}, ...]
    options: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    unit_price_sen: Mapped[int] = mapped_column(Integer)
    quantity: Mapped[int] = mapped_column(Integer)
