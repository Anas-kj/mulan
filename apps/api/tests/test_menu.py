import pytest


def names(rows):
    return [r["name"] for r in rows]


def test_categories_reorder_and_delete(shop_a):
    url = f"{shop_a.base}/categories"
    first = shop_a.ids["category_id"]
    second = shop_a.manager.ok("POST", url, {"name": "Drinks"})["id"]
    assert names(shop_a.manager.ok("PUT", f"{url}/order", {"ids": [second, first]})) == ["Drinks", "Food"]
    assert names(shop_a.cashier.ok("GET", url)) == ["Drinks", "Food"]
    for bad in ([second], [second, second], [second, first, first]):
        assert shop_a.manager("PUT", f"{url}/order", {"ids": bad}).status_code == 422
    assert shop_a.manager("DELETE", f"{url}/{first}").status_code == 409  # has a product
    assert shop_a.manager("DELETE", f"{url}/{second}").status_code == 204


def test_products_reorder_move_and_archive(shop_a, db):
    url = f"{shop_a.base}/products"
    category, dish = shop_a.ids["category_id"], shop_a.ids["product_id"]
    soup = shop_a.manager.ok("POST", url, {"category_id": category, "name": "Soup", "base_price_sen": 700})["id"]
    order_url = f"{shop_a.base}/categories/{category}/products/order"
    assert shop_a.manager("PUT", order_url, {"ids": [soup, dish]}).status_code == 204
    assert names(shop_a.cashier.ok("GET", url)) == ["Soup", "Dish"]

    other = shop_a.manager.ok("POST", f"{shop_a.base}/categories", {"name": "Specials"})["id"]
    assert shop_a.manager.ok("PATCH", f"{url}/{soup}", {"category_id": other})["category_id"] == other

    assert shop_a.manager("DELETE", f"{url}/{soup}").status_code == 204
    assert names(shop_a.cashier.ok("GET", url)) == ["Dish"]
    assert names(shop_a.cashier.ok("GET", f"{url}?include_archived=true")) == ["Dish", "Soup"]
    assert shop_a.manager.ok("GET", f"{url}/{soup}")["archived_at"] is not None


@pytest.mark.parametrize("price", [11.9, 1190.0, "1190", -1, True, None, 10_000_001])
def test_price_must_be_whole_sen(shop_a, price):
    url = f"{shop_a.base}/products/{shop_a.ids['product_id']}"
    assert shop_a.manager("PATCH", url, {"base_price_sen": price}).status_code == 422


@pytest.mark.parametrize("low, high, count, status", [
    (0, 1, 1, 201), (1, 1, 2, 201), (2, 3, 3, 201), (0, 5, 2, 201),
    (2, 1, 3, 422), (0, 0, 1, 422), (-1, 1, 1, 422), (3, 3, 2, 422), (0, 1, 0, 422),
])
def test_option_group_rules_on_create(shop_a, low, high, count, status):
    body = {"name": "G", "min_select": low, "max_select": high, "options": [{"name": str(i)} for i in range(count)]}
    assert shop_a.manager("POST", f"{shop_a.base}/option-groups", body).status_code == status


def test_option_group_rules_on_edit(shop_a):
    url = f"{shop_a.base}/option-groups/{shop_a.ids['group_id']}"  # 0 to 2, two options
    assert shop_a.manager("PATCH", url, {"min_select": 3, "max_select": 3}).status_code == 422
    assert shop_a.manager("PATCH", url, {"min_select": 2, "max_select": 1}).status_code == 422
    assert shop_a.manager.ok("PATCH", url, {"min_select": 2})["min_select"] == 2
    option = f"{url}/options/{shop_a.ids['option_id']}"
    assert shop_a.manager("DELETE", option).status_code == 409  # one option left, but two required
    shop_a.manager.ok("POST", f"{url}/options", {"name": "Cheese", "price_delta_sen": 200})
    assert shop_a.manager("DELETE", option).status_code == 204
    assert names(shop_a.manager.ok("GET", url)["options"]) == ["Own cup", "Cheese"]


def test_option_must_belong_to_the_group_in_the_path(shop_a):
    other = shop_a.manager.ok("POST", f"{shop_a.base}/option-groups", {
        "name": "Other", "min_select": 0, "max_select": 1, "options": [{"name": "A"}, {"name": "B"}],
    })
    url = f"{shop_a.base}/option-groups/{other['id']}/options/{shop_a.ids['option_id']}"
    assert shop_a.manager("PATCH", url, {"name": "X"}).status_code == 404
    assert shop_a.manager("DELETE", url).status_code == 404


def test_groups_are_reusable_and_ordered_per_product(shop_a):
    group = shop_a.ids["group_id"]
    other = shop_a.manager.ok("POST", f"{shop_a.base}/option-groups", {
        "name": "Spice", "min_select": 1, "max_select": 1, "options": [{"name": "Mild"}],
    })["id"]
    second = shop_a.manager.ok("POST", f"{shop_a.base}/products", {
        "category_id": shop_a.ids["category_id"], "name": "Soup", "base_price_sen": 700,
    })["id"]

    def attach(product, ids):
        return shop_a.manager("PUT", f"{shop_a.base}/products/{product}/option-groups", {"option_group_ids": ids})

    assert attach(second, [other, group]).json()["option_group_ids"] == [other, group]
    assert attach(shop_a.ids["product_id"], [group, other]).json()["option_group_ids"] == [group, other]
    listed = {p["name"]: p["option_group_ids"] for p in shop_a.cashier.ok("GET", f"{shop_a.base}/products")}
    assert listed == {"Dish": [group, other], "Soup": [other, group]}
    assert attach(second, [group, group]).status_code == 422

    assert shop_a.manager("DELETE", f"{shop_a.base}/option-groups/{other}").status_code == 409
    attach(second, []), attach(shop_a.ids["product_id"], [])
    assert shop_a.manager("DELETE", f"{shop_a.base}/option-groups/{other}").status_code == 204


def test_branch_price_and_sold_out_do_not_overwrite_each_other(shop_a):
    base = f"{shop_a.base}/branches/{shop_a.ids['branch_id']}/products"
    url = f"{base}/{shop_a.ids['product_id']}"
    assert shop_a.manager.ok("PUT", f"{url}/price", {"price_override_sen": 1250})["price_sen"] == 1250
    row = shop_a.cashier.ok("PUT", f"{url}/sold-out", {"sold_out": True})
    assert (row["price_sen"], row["sold_out"]) == (1250, True)
    row = shop_a.manager.ok("PUT", f"{url}/price", {"price_override_sen": None})
    assert (row["price_sen"], row["price_override_sen"], row["sold_out"]) == (1000, None, True)
    assert shop_a.cashier.ok("GET", base) == [row]


def test_price_override_of_zero_is_free_not_ignored(shop_a):
    url = f"{shop_a.base}/branches/{shop_a.ids['branch_id']}/products/{shop_a.ids['product_id']}/price"
    assert shop_a.manager.ok("PUT", url, {"price_override_sen": 0})["price_sen"] == 0
