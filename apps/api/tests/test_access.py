"""Isolation and permissions for every shop route.

ROUTES must list every route under /shops/{shop_id}; a test fails if one is missing.
Each row: method, path, body builder (given shop A's ids), roles allowed.
"""

import re

import pytest
from sqlalchemy import select

from app.db import Base
from app.main import app
from tests.helpers import Api

OWNER = {"owner"}
MANAGE = {"owner", "manager"}
ALL = {"owner", "manager", "cashier"}


def nothing(ids):
    return None


ROUTES = [
    ("GET", "/shops/{shop_id}", nothing, ALL),
    ("PATCH", "/shops/{shop_id}", lambda i: {"name": "Changed"}, OWNER),
    ("GET", "/shops/{shop_id}/staff", nothing, OWNER),
    ("POST", "/shops/{shop_id}/staff", lambda i: {"email": "spare@example.com", "role": "cashier"}, OWNER),
    ("PATCH", "/shops/{shop_id}/staff/{member_id}", lambda i: {"role": "manager"}, OWNER),
    ("DELETE", "/shops/{shop_id}/staff/{member_id}", nothing, OWNER),
    ("GET", "/shops/{shop_id}/branches", nothing, ALL),
    ("POST", "/shops/{shop_id}/branches", lambda i: {"name": "New"}, MANAGE),
    ("GET", "/shops/{shop_id}/branches/{branch_id}", nothing, ALL),
    ("PATCH", "/shops/{shop_id}/branches/{branch_id}", lambda i: {"name": "Changed"}, MANAGE),
    ("DELETE", "/shops/{shop_id}/branches/{branch_id}", nothing, MANAGE),
    ("PUT", "/shops/{shop_id}/branches/{branch_id}/opening-hours",
     lambda i: {"mon": [{"open": "09:00", "close": "17:00"}]}, MANAGE),
    ("PUT", "/shops/{shop_id}/branches/{branch_id}/orders-paused", lambda i: {"orders_paused": True}, MANAGE),
    ("GET", "/shops/{shop_id}/categories", nothing, ALL),
    ("POST", "/shops/{shop_id}/categories", lambda i: {"name": "New"}, MANAGE),
    ("PUT", "/shops/{shop_id}/categories/order", lambda i: {"ids": [i["category_id"]]}, MANAGE),
    ("GET", "/shops/{shop_id}/categories/{category_id}", nothing, ALL),
    ("PATCH", "/shops/{shop_id}/categories/{category_id}", lambda i: {"name": "Changed"}, MANAGE),
    ("DELETE", "/shops/{shop_id}/categories/{category_id}", nothing, MANAGE),
    ("PUT", "/shops/{shop_id}/categories/{category_id}/products/order",
     lambda i: {"ids": [i["product_id"]]}, MANAGE),
    ("GET", "/shops/{shop_id}/products", nothing, ALL),
    ("POST", "/shops/{shop_id}/products",
     lambda i: {"category_id": i["category_id"], "name": "New", "base_price_sen": 500}, MANAGE),
    ("GET", "/shops/{shop_id}/products/{product_id}", nothing, ALL),
    ("PATCH", "/shops/{shop_id}/products/{product_id}", lambda i: {"base_price_sen": 1}, MANAGE),
    ("DELETE", "/shops/{shop_id}/products/{product_id}", nothing, MANAGE),
    ("PUT", "/shops/{shop_id}/products/{product_id}/option-groups",
     lambda i: {"option_group_ids": [i["group_id"]]}, MANAGE),
    ("GET", "/shops/{shop_id}/option-groups", nothing, ALL),
    ("POST", "/shops/{shop_id}/option-groups",
     lambda i: {"name": "New", "min_select": 1, "max_select": 1, "options": [{"name": "A"}]}, MANAGE),
    ("PUT", "/shops/{shop_id}/option-groups/order", lambda i: {"ids": [i["group_id"]]}, MANAGE),
    ("GET", "/shops/{shop_id}/option-groups/{group_id}", nothing, ALL),
    ("PATCH", "/shops/{shop_id}/option-groups/{group_id}", lambda i: {"max_select": 1}, MANAGE),
    ("DELETE", "/shops/{shop_id}/option-groups/{group_id}", nothing, MANAGE),
    ("POST", "/shops/{shop_id}/option-groups/{group_id}/options", lambda i: {"name": "New"}, MANAGE),
    ("PUT", "/shops/{shop_id}/option-groups/{group_id}/options/order",
     lambda i: {"ids": [i["other_option_id"], i["option_id"]]}, MANAGE),
    ("PATCH", "/shops/{shop_id}/option-groups/{group_id}/options/{option_id}",
     lambda i: {"price_delta_sen": 1}, MANAGE),
    ("DELETE", "/shops/{shop_id}/option-groups/{group_id}/options/{option_id}", nothing, MANAGE),
    ("GET", "/shops/{shop_id}/branches/{branch_id}/products", nothing, ALL),
    ("PUT", "/shops/{shop_id}/branches/{branch_id}/products/{product_id}/price",
     lambda i: {"price_override_sen": 1}, MANAGE),
    ("PUT", "/shops/{shop_id}/branches/{branch_id}/products/{product_id}/sold-out",
     lambda i: {"sold_out": True}, ALL),
]
IDS = [f"{method} {path}" for method, path, *_ in ROUTES]
every_route = pytest.mark.parametrize("method, path, body, roles", ROUTES, ids=IDS)
CHILD_ROUTES = [r for r in ROUTES if len(re.findall(r"{\w+}", r[1])) > 1]


@pytest.fixture(autouse=True)
def spare_user(client, db):
    from tests.helpers import make_user

    return make_user(client, db, "spare@example.com")


def snapshot(db, shop_id):
    """Every row the shop owns, to prove that a refused request changed nothing."""
    db.rollback()
    rows = {}
    for table in Base.metadata.sorted_tables:
        column = table.c.get("shop_id", table.c.id if table.name == "shops" else None)
        if column is not None:
            rows[table.name] = sorted(map(repr, db.execute(select(table).where(column == shop_id))))
    return rows


def test_every_shop_route_is_listed_here():
    actual = {
        (method.upper(), path)
        for path, methods in app.openapi()["paths"].items()
        for method in methods
        if path.startswith("/shops/")
    }
    assert actual == {(method, path) for method, path, *_ in ROUTES}


@every_route
def test_outsider_gets_404_and_changes_nothing(db, shop_a, shop_b, method, path, body, roles):
    before = snapshot(db, shop_a.ids["shop_id"])
    response = shop_b.owner(method, path.format(**shop_a.ids), body(shop_a.ids))
    assert response.status_code == 404, response.text
    assert response.json() == {"detail": "Shop not found"}
    assert snapshot(db, shop_a.ids["shop_id"]) == before


@pytest.mark.parametrize("method, path, body, roles", CHILD_ROUTES, ids=[f"{r[0]} {r[1]}" for r in CHILD_ROUTES])
def test_own_shop_id_with_another_shops_row_gets_404(db, shop_a, shop_b, method, path, body, roles):
    """The classic bypass: a valid membership for shop B, but ids that belong to shop A."""
    a, b = shop_a.ids["shop_id"], shop_b.ids["shop_id"]
    before = snapshot(db, a), snapshot(db, b)
    for param in set(re.findall(r"{(\w+)}", path)) - {"shop_id"}:
        mixed = shop_b.ids | {param: shop_a.ids[param]}
        response = shop_b.owner(method, path.format(**mixed), body(mixed))
        assert response.status_code == 404, (param, response.text)
    assert (snapshot(db, a), snapshot(db, b)) == before


@every_route
def test_anonymous_gets_401(client, shop_a, method, path, body, roles):
    assert Api(client)(method, path.format(**shop_a.ids), body(shop_a.ids)).status_code == 401


@every_route
@pytest.mark.parametrize("role", sorted(ALL))
def test_role_permissions(db, shop_a, method, path, body, roles, role):
    if (method, path) == ("DELETE", "/shops/{shop_id}/categories/{category_id}"):
        shop_a.ids["category_id"] = shop_a.owner.ok("POST", f"{shop_a.base}/categories", {"name": "Empty"})["id"]
    before = snapshot(db, shop_a.ids["shop_id"])
    response = getattr(shop_a, role)(method, path.format(**shop_a.ids), body(shop_a.ids))
    if role in roles:
        assert response.is_success, response.text
    else:
        assert response.status_code == 403, response.text
        assert snapshot(db, shop_a.ids["shop_id"]) == before


# Ids can also be smuggled in through the body.
BODY_IDS = {
    "create product in category": (
        "POST", "/products", lambda a, b: {"category_id": a["category_id"], "name": "X", "base_price_sen": 1}),
    "move product to category": ("PATCH", "/products/{product_id}", lambda a, b: {"category_id": a["category_id"]}),
    "attach option group": (
        "PUT", "/products/{product_id}/option-groups", lambda a, b: {"option_group_ids": [b["group_id"], a["group_id"]]}),
    "reorder categories": ("PUT", "/categories/order", lambda a, b: {"ids": [b["category_id"], a["category_id"]]}),
    "reorder products": (
        "PUT", "/categories/{category_id}/products/order", lambda a, b: {"ids": [b["product_id"], a["product_id"]]}),
    "reorder option groups": ("PUT", "/option-groups/order", lambda a, b: {"ids": [b["group_id"], a["group_id"]]}),
    "reorder options": (
        "PUT", "/option-groups/{group_id}/options/order", lambda a, b: {"ids": [b["option_id"], a["option_id"]]}),
}


@pytest.mark.parametrize("method, path, body", BODY_IDS.values(), ids=BODY_IDS.keys())
def test_another_shops_id_in_the_body_gets_404(db, shop_a, shop_b, method, path, body):
    a, b = shop_a.ids["shop_id"], shop_b.ids["shop_id"]
    before = snapshot(db, a), snapshot(db, b)
    url = shop_b.base + path.format(**shop_b.ids)
    assert shop_b.owner(method, url, body(shop_a.ids, shop_b.ids)).status_code == 404
    assert (snapshot(db, a), snapshot(db, b)) == before


def test_shop_id_in_the_body_is_rejected(shop_a, shop_b):
    body = {"name": "X", "shop_id": shop_a.ids["shop_id"]}
    assert shop_b.owner("POST", f"{shop_b.base}/categories", body).status_code == 422


def test_lists_only_show_own_shop(shop_a, shop_b):
    for path in ("staff", "branches", "categories", "products", "option-groups"):
        a = {row["id"] for row in shop_a.owner.ok("GET", f"{shop_a.base}/{path}")}
        b = {row["id"] for row in shop_b.owner.ok("GET", f"{shop_b.base}/{path}")}
        assert a and b and not a & b
