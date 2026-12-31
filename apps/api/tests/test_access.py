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
    before = snapshot(db, shop_a.ids["shop_id"])
    response = getattr(shop_a, role)(method, path.format(**shop_a.ids), body(shop_a.ids))
    if role in roles:
        assert response.is_success, response.text
    else:
        assert response.status_code == 403, response.text
        assert snapshot(db, shop_a.ids["shop_id"]) == before
