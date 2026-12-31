from dataclasses import dataclass, field

from app.models import Membership, User
from app.security import create_access_token


class Api:
    """A signed-in caller. Use `anonymous` for no login."""

    def __init__(self, client, user_id=None):
        self.client = client
        self.user_id = user_id
        self.headers = {"Authorization": f"Bearer {create_access_token(user_id)}"} if user_id else {}

    def __call__(self, method, path, body=None):
        return self.client.request(method, path, json=body, headers=self.headers)

    def ok(self, method, path, body=None):
        response = self(method, path, body)
        assert response.is_success, (method, path, response.status_code, response.text)
        return response.json() if response.content else None


@dataclass
class ShopKit:
    """A shop with one user per role. `ids` holds the ids used to fill in route paths."""

    owner: Api
    manager: Api
    cashier: Api
    ids: dict = field(default_factory=dict)

    @property
    def base(self):
        return f"/shops/{self.ids['shop_id']}"


def make_user(client, db, email):
    # Skips the API so tests do not pay for Argon2 on every user.
    user = User(email=email, name=email.split("@")[0], password_hash="unused")
    db.add(user)
    db.commit()
    return Api(client, user.id)


def make_shop(client, db, slug):
    owner, manager, cashier = (make_user(client, db, f"{role}@{slug}.example.com") for role in ("owner", "manager", "cashier"))
    shop = owner.ok("POST", "/shops", {"name": slug.title(), "slug": slug})
    kit = ShopKit(owner, manager, cashier, {"shop_id": shop["id"]})
    for role, person in (("manager", manager), ("cashier", cashier)):
        membership = Membership(shop_id=shop["id"], user_id=person.user_id, role=role)
        db.add(membership)
        db.commit()
        kit.ids["member_id"] = str(membership.id)  # ends as the cashier
    kit.ids["branch_id"] = owner.ok("POST", f"{kit.base}/branches", {"name": "Main"})["id"]
    category = owner.ok("POST", f"{kit.base}/categories", {"name": "Food"})
    product = owner.ok("POST", f"{kit.base}/products", {
        "category_id": category["id"], "name": "Dish", "base_price_sen": 1000,
    })
    group = owner.ok("POST", f"{kit.base}/option-groups", {
        "name": "Extras", "min_select": 0, "max_select": 2,
        "options": [{"name": "Egg", "price_delta_sen": 150}, {"name": "Own cup", "price_delta_sen": -50}],
    })
    kit.ids |= {
        "category_id": category["id"], "product_id": product["id"], "group_id": group["id"],
        "option_id": group["options"][0]["id"], "other_option_id": group["options"][1]["id"],
    }
    return kit
