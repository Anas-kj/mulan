"""Create the demo shops: python -m app.seed

Each JSON file in seed_data is one shop. They all go through the same loader and the same validation
as the API, so a new kind of shop needs new data, never new code. Shops that already exist are skipped.
"""

import json
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_engine
from app.models import (
    Branch, BranchProduct, Category, Membership, Option, OptionGroup, Product, ProductOptionGroup, Role, Shop, User,
)
from app.schemas import BranchCreate, CategoryCreate, OptionGroupCreate, ProductCreate, RegisterIn, ShopCreate
from app.security import hash_password

SEED_DATA = Path(__file__).parent / "seed_data"


def seed_shop(db: Session, data: dict, password: str) -> bool:
    """Add one shop to the session. Returns False if its slug is already taken."""
    shop = Shop(**ShopCreate(**data["shop"]).model_dump())
    if db.scalar(select(Shop.id).where(Shop.slug == shop.slug)):
        return False
    account = RegisterIn(**data["owner"], password=password)
    owner = db.scalar(select(User).where(User.email == account.email))
    if owner is None:
        owner = User(email=account.email, name=account.name, password_hash=hash_password(account.password))
    db.add_all([shop, owner])
    db.flush()
    db.add(Membership(shop_id=shop.id, user_id=owner.id, role=Role.owner))

    branches = {}
    for row in data["branches"]:
        branches[row["name"]] = Branch(shop_id=shop.id, **BranchCreate(**row).model_dump())
        db.add(branches[row["name"]])
        db.flush()  # one at a time, so the first in the file is the first branch

    groups = {}
    for position, row in enumerate(data["option_groups"]):
        body = OptionGroupCreate(**{k: v for k, v in row.items() if k != "key"})
        if body.min_select > min(body.max_select, len(body.options)):
            raise ValueError(f"{body.name}: min_select is too high")
        group = OptionGroup(shop_id=shop.id, sort_order=position, **body.model_dump(exclude={"options"}))
        groups[row["key"]] = group
        db.add(group)
        db.flush()
        db.add_all(
            Option(shop_id=shop.id, option_group_id=group.id, sort_order=i, **option.model_dump())
            for i, option in enumerate(body.options)
        )

    for category_position, row in enumerate(data["categories"]):
        category = Category(
            shop_id=shop.id, sort_order=category_position, **CategoryCreate(name=row["name"]).model_dump()
        )
        db.add(category)
        db.flush()
        for position, item in enumerate(row["products"]):
            prices, sold_out_at = item.get("branch_prices", {}), item.get("sold_out_at", [])
            extra = {"option_groups", "branch_prices", "sold_out_at"}
            body = ProductCreate(category_id=category.id, **{k: v for k, v in item.items() if k not in extra})
            product = Product(shop_id=shop.id, sort_order=position, **body.model_dump())
            db.add(product)
            db.flush()
            db.add_all(
                ProductOptionGroup(
                    shop_id=shop.id, product_id=product.id, option_group_id=groups[key].id, sort_order=i
                )
                for i, key in enumerate(item.get("option_groups", []))
            )
            db.add_all(
                BranchProduct(
                    shop_id=shop.id,
                    branch_id=branches[name].id,
                    product_id=product.id,
                    price_override_sen=prices.get(name),
                    sold_out=name in sold_out_at,
                )
                for name in sorted({*prices, *sold_out_at})
            )
    db.flush()
    return True


def main() -> None:
    password = get_settings().seed_owner_password
    if not password:
        sys.exit("Set SEED_OWNER_PASSWORD in .env first")
    with Session(get_engine()) as db:
        for path in sorted(SEED_DATA.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            created = seed_shop(db, data, password)
            db.commit()
            print(f"{data['shop']['slug']}: {'created' if created else 'already exists, skipped'}")


if __name__ == "__main__":
    main()
