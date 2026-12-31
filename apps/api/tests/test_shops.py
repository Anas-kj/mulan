import pytest

from tests.helpers import make_user


def test_creator_becomes_owner(client, db):
    user = make_user(client, db, "new@example.com")
    shop = user.ok("POST", "/shops", {"name": "Kedai", "slug": "kedai"})
    assert (shop["payment_method"], shop["status"], shop["timezone"]) == ("counter", "active", "Asia/Kuala_Lumpur")
    assert user.ok("GET", "/auth/me")["shops"] == [
        {"shop_id": shop["id"], "shop_name": "Kedai", "shop_slug": "kedai", "role": "owner"}
    ]


def test_create_shop_needs_login(client):
    assert client.post("/shops", json={"name": "Kedai", "slug": "kedai"}).status_code == 401


def test_slug_is_unique(shop_a, shop_b):
    assert shop_a.owner("POST", "/shops", {"name": "X", "slug": "shop-b"}).status_code == 409
    assert shop_a.owner("PATCH", shop_a.base, {"slug": "shop-b"}).status_code == 409
    assert shop_a.owner("PATCH", shop_a.base, {"slug": "shop-a", "name": "Same link"}).status_code == 200


def test_update_branding_and_clear_it(shop_a):
    changes = {"logo_url": "https://example.com/l.png", "brand_color": "#c8102e"}
    updated = shop_a.owner.ok("PATCH", shop_a.base, changes)
    assert {k: updated[k] for k in changes} == changes
    assert shop_a.owner.ok("PATCH", shop_a.base, {"logo_url": None})["logo_url"] is None


@pytest.mark.parametrize("change", [
    {"slug": "Not A Slug"}, {"slug": "-x-"}, {"brand_color": "red"}, {"logo_url": "javascript:alert(1)"},
    {"timezone": "Mars/Base"}, {"payment_method": "card"}, {"name": None}, {"name": "a\u0000b"},
    {"status": "active"}, {"id": "x"},
])
def test_update_rejects_bad_or_protected_fields(shop_a, change):
    assert shop_a.owner("PATCH", shop_a.base, change).status_code == 422
