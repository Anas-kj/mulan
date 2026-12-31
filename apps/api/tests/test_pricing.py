import uuid
from datetime import UTC, datetime

import pytest

from app.models import BranchProduct, Option, OptionGroup, Product
from app.pricing import SelectionError, price_item


def group(name, low, high, **options):
    rows = [Option(id=uuid.uuid4(), name=k, price_delta_sen=v) for k, v in options.items()]
    return OptionGroup(id=uuid.uuid4(), name=name, min_select=low, max_select=high), rows


SIZE = group("Size", 1, 1, Small=0, Large=200)
EXTRAS = group("Extras", 0, 2, Egg=150, Cheese=180, OwnCup=-50)
GROUPS = [SIZE, EXTRAS]
BY_NAME = {o.name: o.id for _, options in GROUPS for o in options}


def price(*chosen, base=1000, exception=None, groups=GROUPS, **product):
    item = Product(name="Tea", base_price_sen=base, **product)
    return price_item(item, exception, groups, [BY_NAME[c] for c in chosen])


@pytest.mark.parametrize("chosen, expected", [
    (["Small"], 1000), (["Large"], 1200), (["Large", "Egg", "Cheese"], 1530), (["Small", "OwnCup"], 950),
])
def test_adds_option_prices(chosen, expected):
    assert price(*chosen).unit_price_sen == expected


def test_copies_names_in_menu_order():
    item = price("Egg", "Large")
    assert item.product_name == "Tea"
    assert item.options == [
        {"group": "Size", "option": "Large", "price_delta_sen": 200},
        {"group": "Extras", "option": "Egg", "price_delta_sen": 150},
    ]


@pytest.mark.parametrize("chosen, message", [
    ([], "Size: choose at least 1"),
    (["Egg"], "Size: choose at least 1"),
    (["Small", "Large"], "Size: choose at most 1"),
    (["Small", "Egg", "Cheese", "OwnCup"], "Extras: choose at most 2"),
    (["Small", "Small"], "chosen twice"),
])
def test_min_and_max_select(chosen, message):
    with pytest.raises(SelectionError, match=message):
        price(*chosen)


def test_option_from_a_group_not_attached_to_the_product():
    with pytest.raises(SelectionError, match="not available"):
        price("Small", "Egg", groups=[SIZE])


def test_branch_override_replaces_the_base_price():
    assert price("Large", exception=BranchProduct(price_override_sen=1500, sold_out=False)).unit_price_sen == 1700
    assert price("Large", exception=BranchProduct(price_override_sen=0, sold_out=False)).unit_price_sen == 200
    assert price("Large", exception=BranchProduct(price_override_sen=None, sold_out=False)).unit_price_sen == 1200


def test_sold_out_and_archived_cannot_be_priced():
    with pytest.raises(SelectionError, match="sold out"):
        price("Small", exception=BranchProduct(price_override_sen=None, sold_out=True))
    with pytest.raises(SelectionError, match="no longer available"):
        price("Small", archived_at=datetime.now(UTC))


def test_price_never_goes_below_zero():
    assert price("Small", "OwnCup", base=20).unit_price_sen == 0
