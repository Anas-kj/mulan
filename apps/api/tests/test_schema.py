"""The database itself must refuse cross-shop references, with no help from the API."""

import uuid

import pytest
from alembic import command
from sqlalchemy import DateTime, Float, Numeric, inspect
from sqlalchemy.exc import IntegrityError

from app.db import Base, get_engine
from app.models import (
    Branch, BranchProduct, Category, Option, OptionGroup, Order, OrderItem, Product, ProductOptionGroup, Shop,
)


def make_shop(db, slug):
    ids = {k: uuid.uuid4() for k in ("shop_id", "branch_id", "category_id", "product_id", "option_group_id", "order_id")}
    shop_id = ids["shop_id"]
    db.add(Shop(id=shop_id, name=slug, slug=slug))
    db.flush()
    db.add_all([
        Branch(id=ids["branch_id"], shop_id=shop_id, name="Main"),
        Category(id=ids["category_id"], shop_id=shop_id, name="Food"),
        OptionGroup(id=ids["option_group_id"], shop_id=shop_id, name="Choice", min_select=0, max_select=1),
    ])
    db.flush()
    db.add_all([
        Product(id=ids["product_id"], shop_id=shop_id, category_id=ids["category_id"], name="Dish", base_price_sen=100),
        Order(id=ids["order_id"], shop_id=shop_id, branch_id=ids["branch_id"], total_sen=100),
    ])
    db.commit()
    return ids


# (description, function building a row for shop `a`, using `x` for the reference under test)
CROSS_SHOP = {
    "product.category": lambda a, x: Product(shop_id=a["shop_id"], category_id=x["category_id"], name="P", base_price_sen=1),
    "option.group": lambda a, x: Option(shop_id=a["shop_id"], option_group_id=x["option_group_id"], name="O"),
    "product_option_group.product": lambda a, x: ProductOptionGroup(
        shop_id=a["shop_id"], product_id=x["product_id"], option_group_id=a["option_group_id"]),
    "product_option_group.group": lambda a, x: ProductOptionGroup(
        shop_id=a["shop_id"], product_id=a["product_id"], option_group_id=x["option_group_id"]),
    "branch_product.branch": lambda a, x: BranchProduct(
        shop_id=a["shop_id"], branch_id=x["branch_id"], product_id=a["product_id"]),
    "branch_product.product": lambda a, x: BranchProduct(
        shop_id=a["shop_id"], branch_id=a["branch_id"], product_id=x["product_id"]),
    "order.branch": lambda a, x: Order(shop_id=a["shop_id"], branch_id=x["branch_id"], total_sen=1),
    "order_item.order": lambda a, x: OrderItem(
        shop_id=a["shop_id"], order_id=x["order_id"], product_id=a["product_id"], product_name="P", unit_price_sen=1, quantity=1),
    "order_item.product": lambda a, x: OrderItem(
        shop_id=a["shop_id"], order_id=a["order_id"], product_id=x["product_id"], product_name="P", unit_price_sen=1, quantity=1),
}


@pytest.mark.parametrize("build", CROSS_SHOP.values(), ids=CROSS_SHOP.keys())
def test_database_rejects_cross_shop_reference(db, build):
    a, b = make_shop(db, "shop-a"), make_shop(db, "shop-b")
    db.add(build(a, a))  # the same row is fine within one shop
    db.flush()
    db.rollback()
    db.add(build(a, b))
    with pytest.raises(IntegrityError, match="violates foreign key constraint"):
        db.flush()


def test_every_shop_owned_reference_includes_shop_id():
    """Guards future tables: a plain foreign key between shop-owned tables would reopen the hole."""
    inspector = inspect(get_engine())
    owned = {t.name for t in Base.metadata.tables.values() if "shop_id" in t.c}
    assert len(owned) == 10
    for table in owned:
        for fk in inspector.get_foreign_keys(table):
            if fk["referred_table"] in owned:
                assert "shop_id" in fk["constrained_columns"], (table, fk["name"])


def test_money_is_integer_and_times_are_timezone_aware():
    for table in Base.metadata.tables.values():
        for column in table.c:
            if column.name.endswith("_sen"):
                assert column.type.python_type is int, column
            if isinstance(column.type, (Float, Numeric)):
                assert column.name in {"latitude", "longitude"}, column
            if isinstance(column.type, DateTime):
                assert column.type.timezone, column


def test_defaults(db):
    shop = db.get(Shop, make_shop(db, "shop-a")["shop_id"])
    assert (shop.timezone, shop.payment_method, shop.status) == ("Asia/Kuala_Lumpur", "counter", "active")


def test_models_match_migrations(alembic_config):
    command.check(alembic_config)


def test_migrations_can_be_reversed(alembic_config):
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
