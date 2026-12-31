from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db import Db
from app.deps import CurrentUser, Member, Owner
from app.models import Membership, Role, Shop
from app.schemas import ShopCreate, ShopOut, ShopUpdate

router = APIRouter(prefix="/shops", tags=["shops"])


def _check_slug_free(db: Db, slug: str) -> None:
    if db.scalar(select(Shop.id).where(Shop.slug == slug)):
        raise HTTPException(409, "This shop link is already taken")


@router.post("", status_code=201)
def create_shop(body: ShopCreate, user: CurrentUser, db: Db) -> ShopOut:
    _check_slug_free(db, body.slug)
    shop = Shop(**body.model_dump())
    db.add(shop)
    db.flush()
    db.add(Membership(shop_id=shop.id, user_id=user.id, role=Role.owner))
    db.commit()
    return ShopOut.model_validate(shop)


@router.get("/{shop_id}")
def read_shop(access: Member, db: Db) -> ShopOut:
    return ShopOut.model_validate(db.get(Shop, access.shop_id))


@router.patch("/{shop_id}")
def update_shop(body: ShopUpdate, access: Owner, db: Db) -> ShopOut:
    shop = db.get(Shop, access.shop_id)
    changes = body.model_dump(exclude_unset=True)
    if changes.get("slug", shop.slug) != shop.slug:
        _check_slug_free(db, changes["slug"])
    for field, value in changes.items():
        setattr(shop, field, value)
    db.commit()
    return ShopOut.model_validate(shop)
