import json

import pytest

from app.seed import SEED_DATA, seed_shop


@pytest.fixture
def seeded(client, db):
    for path in SEED_DATA.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert seed_shop(db, data, "a-test-password")
        db.commit()
        assert not seed_shop(db, data, "a-test-password")  # safe to run twice
    return lambda slug, **params: client.get(f"/public/shops/{slug}/menu", params=params).json()


def products(menu):
    return {p["name"]: p for c in menu["categories"] for p in c["products"]}


def test_mulanfullcha_matches_the_demo(seeded):
    menu = seeded("mulanfullcha")
    items = products(menu)
    assert menu["branch"]["name"] == "Bell Avenue"
    assert [c["name"] for c in menu["categories"]] == [
        "Wellness Tea", "Milk Tea", "Fruit Tea", "Herbal Tea", "Coffee", "Noodles", "Main Dish", "Sticky Rice",
        "Rice & Sides"]
    assert len(items) == 31
    assert sum(p["price_sen"] for p in items.values()) == 34900  # same total as menu.ts
    assert {n for n, p in items.items() if p["sold_out"]} == {"Berry No Worries", "Nasi Lemak", "Mee Sungai Lembing"}
    assert [g["name"] for g in items["Americano"]["option_groups"]] == ["Temperature", "Sweetness"]
    side = items["Ayam Kicap"]["option_groups"][0]
    assert [(o["name"], o["price_delta_sen"]) for o in side["options"]] == [
        ("No side", 0), ("With rice", 280), ("With noodles", 280)]


def test_second_cafe_has_a_different_structure(seeded, client):
    menu = seeded("kopi-lorong-senja")
    assert products(menu)["Kopi O"]["price_sen"] == 320
    rules = {(g["min_select"], g["max_select"]) for p in products(menu).values() for g in p["option_groups"]}
    assert rules == {(1, 1), (0, 3), (2, 2), (0, 1)}

    login = client.post("/auth/login", json={
        "email": "owner@kopi-lorong-senja.example.com", "password": "a-test-password"}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    [shop] = client.get("/auth/me", headers=headers).json()["shops"]
    kiosk = client.get(f"/shops/{shop['shop_id']}/branches", headers=headers).json()[1]
    items = products(seeded("kopi-lorong-senja", branch_id=kiosk["id"]))
    assert items["Kopi O"]["price_sen"] == 520
    assert items["Roti Telur Goyang"]["sold_out"]
