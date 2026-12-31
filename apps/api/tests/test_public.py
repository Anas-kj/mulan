import uuid

import pytest

from app.models import Shop
from tests.helpers import make_user

ALWAYS = {d: [{"open": "00:00", "close": "24:00"}] for d in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")}


@pytest.fixture
def menu(client):
    def get(slug="shop-a", **params):
        return client.get(f"/public/shops/{slug}/menu", params=params)

    return get


def only_product(response):
    return response.json()["categories"][0]["products"][0]


def test_menu_shape_leaks_nothing_private(shop_a, menu):
    """Exact key sets: adding a field to the public response must be a deliberate change here."""
    shop_a.manager.ok("PUT", f"{shop_a.base}/products/{shop_a.ids['product_id']}/option-groups",
                      {"option_group_ids": [shop_a.ids["group_id"]]})
    response = menu()
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"shop", "branch", "categories"}
    assert set(body["shop"]) == {"name", "slug", "logo_url", "cover_url", "brand_color", "timezone"}
    assert set(body["branch"]) == {"id", "name", "address", "latitude", "longitude", "opening_hours",
                                   "is_open", "orders_paused", "accepting_orders"}
    assert set(body["categories"][0]) == {"id", "name", "products"}
    product = only_product(response)
    assert set(product) == {"id", "name", "description", "image_url", "price_sen", "sold_out", "option_groups"}
    assert set(product["option_groups"][0]) == {"id", "name", "min_select", "max_select", "options"}
    assert set(product["option_groups"][0]["options"][0]) == {"id", "name", "price_delta_sen"}
    assert shop_a.ids["shop_id"] not in response.text
    assert "example.com" not in response.text  # staff emails


def test_price_and_sold_out_are_per_branch(shop_a, menu):
    second = shop_a.manager.ok("POST", f"{shop_a.base}/branches", {"name": "Second"})["id"]
    url = f"{shop_a.base}/branches/{second}/products/{shop_a.ids['product_id']}"
    shop_a.manager.ok("PUT", f"{url}/price", {"price_override_sen": 1300})
    shop_a.cashier.ok("PUT", f"{url}/sold-out", {"sold_out": True})

    there, here = only_product(menu(branch_id=second)), only_product(menu(branch_id=shop_a.ids["branch_id"]))
    assert (there["price_sen"], there["sold_out"]) == (1300, True)
    assert (here["price_sen"], here["sold_out"]) == (1000, False)
    assert menu().json()["branch"]["name"] == "Main"  # the first branch by default


def test_open_status(shop_a, menu):
    branch = f"{shop_a.base}/branches/{shop_a.ids['branch_id']}"

    def status():
        b = menu().json()["branch"]
        return b["is_open"], b["orders_paused"], b["accepting_orders"]

    assert status() == (False, False, False)  # no hours set
    shop_a.manager.ok("PUT", f"{branch}/opening-hours", ALWAYS)
    assert status() == (True, False, True)
    shop_a.manager.ok("PUT", f"{branch}/orders-paused", {"orders_paused": True})
    assert status() == (True, True, False)


def test_archived_products_and_empty_categories_are_hidden(shop_a, menu):
    shop_a.manager.ok("POST", f"{shop_a.base}/categories", {"name": "Empty"})
    assert [c["name"] for c in menu().json()["categories"]] == ["Food"]
    shop_a.manager.ok("DELETE", f"{shop_a.base}/products/{shop_a.ids['product_id']}")
    assert menu().json()["categories"] == []


def test_not_found(shop_a, shop_b, menu, db):
    assert menu("no-such-shop").status_code == 404
    assert menu("a%00b").status_code == 404
    assert menu(branch_id=uuid.uuid4()).status_code == 404
    assert menu(branch_id=shop_b.ids["branch_id"]).status_code == 404
    db.get(Shop, uuid.UUID(shop_a.ids["shop_id"])).status = "suspended"
    db.commit()
    assert menu().status_code == 404


def test_shop_without_branches(client, db, menu):
    make_user(client, db, "new@example.com").ok("POST", "/shops", {"name": "New", "slug": "new-shop"})
    assert menu("new-shop").json()["branch"] is None
