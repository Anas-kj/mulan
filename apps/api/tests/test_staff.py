import threading

from app.models import Membership
from tests.helpers import make_user


def staff_url(kit, member=None):
    return f"{kit.base}/staff" + (f"/{member['id']}" if member else "")


def owner_row(kit):
    return next(m for m in kit.owner.ok("GET", staff_url(kit)) if m["role"] == "owner")


def test_owner_adds_changes_and_removes_staff(client, db, shop_a):
    person = make_user(client, db, "siti@example.com")
    added = shop_a.owner.ok("POST", staff_url(shop_a), {"email": "Siti@example.com", "role": "cashier"})
    assert (added["email"], added["role"]) == ("siti@example.com", "cashier")
    assert person("GET", shop_a.base).status_code == 200

    assert shop_a.owner.ok("PATCH", staff_url(shop_a, added), {"role": "manager"})["role"] == "manager"
    assert shop_a.owner("DELETE", staff_url(shop_a, added)).status_code == 204
    # Removal takes effect at once, although the person's access token is still valid.
    assert person("GET", shop_a.base).status_code == 404


def test_add_staff_errors(shop_a):
    url = staff_url(shop_a)
    assert shop_a.owner("POST", url, {"email": "ghost@example.com", "role": "cashier"}).status_code == 404
    assert shop_a.owner("POST", url, {"email": "cashier@shop-a.example.com", "role": "manager"}).status_code == 409
    assert shop_a.owner("POST", url, {"email": "cashier@shop-a.example.com", "role": "admin"}).status_code == 422


def test_last_owner_cannot_be_removed_or_demoted(shop_a):
    url = staff_url(shop_a, owner_row(shop_a))
    assert shop_a.owner("DELETE", url).status_code == 409
    assert shop_a.owner("PATCH", url, {"role": "manager"}).status_code == 409
    assert owner_row(shop_a)["role"] == "owner"


def test_owner_can_leave_once_there_is_another(shop_a):
    first = owner_row(shop_a)
    shop_a.owner.ok("PATCH", f"{shop_a.base}/staff/{shop_a.ids['member_id']}", {"role": "owner"})
    assert shop_a.owner("DELETE", staff_url(shop_a, first)).status_code == 204
    # The former cashier is now the only owner, so is protected in turn.
    assert shop_a.cashier("DELETE", f"{shop_a.base}/staff/{shop_a.ids['member_id']}").status_code == 409


def test_an_owner_of_another_shop_does_not_count(shop_a, shop_b):
    assert shop_a.owner("DELETE", staff_url(shop_a, owner_row(shop_a))).status_code == 409


def test_two_owners_cannot_remove_each_other_at_once(shop_a, db):
    first, second = owner_row(shop_a)["id"], shop_a.ids["member_id"]
    shop_a.owner.ok("PATCH", f"{shop_a.base}/staff/{second}", {"role": "owner"})
    for _ in range(10):
        start, codes = threading.Barrier(2), []

        def remove(api, target):
            start.wait()
            codes.append(api("PATCH", f"{shop_a.base}/staff/{target}", {"role": "manager"}).status_code)

        threads = [
            threading.Thread(target=remove, args=(shop_a.owner, second)),
            threading.Thread(target=remove, args=(shop_a.cashier, first)),
        ]
        [t.start() for t in threads]
        [t.join() for t in threads]

        db.expire_all()
        rows = [db.get(Membership, i) for i in (first, second)]
        assert sum(m.role == "owner" for m in rows) == 1, codes
        for m in rows:
            m.role = "owner"
        db.commit()
