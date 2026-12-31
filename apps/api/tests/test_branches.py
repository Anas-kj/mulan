from datetime import UTC, datetime

import pytest

from app.hours import is_open
from app.models import Order

KL = "Asia/Kuala_Lumpur"


def branch_url(kit, tail=""):
    return f"{kit.base}/branches/{kit.ids['branch_id']}{tail}"


def test_branch_crud(shop_a):
    created = shop_a.manager.ok("POST", f"{shop_a.base}/branches", {
        "name": "Bell Avenue", "address": "Sepang", "latitude": 2.83, "longitude": 101.7,
    })
    url = f"{shop_a.base}/branches/{created['id']}"
    assert shop_a.manager.ok("PATCH", url, {"address": "Kota Warisan"})["address"] == "Kota Warisan"
    assert [b["name"] for b in shop_a.cashier.ok("GET", f"{shop_a.base}/branches")] == ["Main", "Bell Avenue"]
    assert shop_a.manager("DELETE", url).status_code == 204
    assert shop_a.manager("GET", url).status_code == 404


@pytest.mark.parametrize("change", [
    {"latitude": 91, "longitude": 0}, {"latitude": 3.1}, {"latitude": None}, {"name": None}, {"shop_id": "x"},
])
def test_branch_update_validation(shop_a, change):
    assert shop_a.manager("PATCH", branch_url(shop_a), change).status_code == 422


def test_branch_with_orders_cannot_be_deleted(shop_a, db):
    db.add(Order(shop_id=shop_a.ids["shop_id"], branch_id=shop_a.ids["branch_id"], total_sen=0))
    db.commit()
    assert shop_a.manager("DELETE", branch_url(shop_a)).status_code == 409


def test_pause_and_resume_orders(shop_a):
    url = branch_url(shop_a, "/orders-paused")
    assert shop_a.manager.ok("PUT", url, {"orders_paused": True})["orders_paused"] is True
    assert shop_a.manager.ok("PUT", url, {"orders_paused": False})["orders_paused"] is False


@pytest.mark.parametrize("hours, valid", [
    ({"mon": [{"open": "08:00", "close": "14:00"}, {"open": "18:00", "close": "22:00"}]}, True),
    ({"mon": [{"open": "00:00", "close": "24:00"}], "tue": [{"open": "00:00", "close": "24:00"}]}, True),
    ({"mon": [{"open": "08:00", "close": "14:00"}, {"open": "13:59", "close": "22:00"}]}, False),
    ({"mon": [{"open": "20:00", "close": "03:00"}], "tue": [{"open": "02:00", "close": "09:00"}]}, False),
    ({"sun": [{"open": "20:00", "close": "03:00"}], "mon": [{"open": "02:00", "close": "09:00"}]}, False),
    ({"mon": [{"open": "09:00", "close": "09:00"}]}, False),
    ({"mon": [{"open": "9am", "close": "17:00"}]}, False),
    ({"mon": [{"open": "25:00", "close": "26:00"}]}, False),
    ({"monday": []}, False),
])
def test_opening_hours_validation(shop_a, hours, valid):
    response = shop_a.manager("PUT", branch_url(shop_a, "/opening-hours"), hours)
    assert response.status_code == (200 if valid else 422), response.text
    if valid:
        assert response.json()["opening_hours"]["mon"] == hours["mon"]


@pytest.mark.parametrize("utc, expected", [
    # 2027-01-04 is a Monday. Kuala Lumpur is UTC+8.
    ((2027, 1, 4, 3, 29), False),   # Mon 11:29
    ((2027, 1, 4, 3, 30), True),    # Mon 11:30, opens
    ((2027, 1, 4, 15, 30), False),  # Mon 23:30, closes
    ((2027, 1, 10, 17, 0), True),   # Mon 01:00, still in Sunday's late period
    ((2027, 1, 10, 18, 0), False),  # Mon 02:00, Sunday's late period ends
    ((2027, 1, 5, 5, 0), False),    # Tue, no hours
])
def test_is_open_uses_shop_time_and_runs_past_midnight(utc, expected):
    hours = {"mon": [{"open": "11:30", "close": "23:30"}], "sun": [{"open": "18:00", "close": "02:00"}]}
    assert is_open(hours, KL, datetime(*utc, tzinfo=UTC)) is expected


def test_is_open_follows_each_shops_timezone():
    hours = {"mon": [{"open": "11:00", "close": "12:00"}]}
    now = datetime(2027, 1, 4, 3, 30, tzinfo=UTC)
    assert is_open(hours, KL, now) and not is_open(hours, "UTC", now)
