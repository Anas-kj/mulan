import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db import Db
from app.deps import Manager, Member, get_owned
from app.menu import apply_order, next_sort_order
from app.models import Category, Product
from app.schemas import CategoryCreate, CategoryOut, CategoryUpdate, OrderIn

router = APIRouter(prefix="/shops/{shop_id}/categories", tags=["categories"])


def _all(db: Db, shop_id: uuid.UUID) -> list[Category]:
    query = select(Category).where(Category.shop_id == shop_id)
    return list(db.scalars(query.order_by(Category.sort_order, Category.created_at, Category.id)))


@router.get("")
def list_categories(access: Member, db: Db) -> list[CategoryOut]:
    return [CategoryOut.model_validate(c) for c in _all(db, access.shop_id)]


@router.post("", status_code=201)
def create_category(body: CategoryCreate, access: Manager, db: Db) -> CategoryOut:
    position = next_sort_order(db, Category, Category.shop_id == access.shop_id)
    category = Category(shop_id=access.shop_id, name=body.name, sort_order=position)
    db.add(category)
    db.commit()
    return CategoryOut.model_validate(category)


@router.put("/order")
def reorder_categories(body: OrderIn, access: Manager, db: Db) -> list[CategoryOut]:
    apply_order(_all(db, access.shop_id), body.ids)
    db.commit()
    return [CategoryOut.model_validate(c) for c in _all(db, access.shop_id)]


@router.get("/{category_id}")
def read_category(category_id: uuid.UUID, access: Member, db: Db) -> CategoryOut:
    return CategoryOut.model_validate(get_owned(db, Category, access.shop_id, category_id))


@router.patch("/{category_id}")
def update_category(category_id: uuid.UUID, body: CategoryUpdate, access: Manager, db: Db) -> CategoryOut:
    category = get_owned(db, Category, access.shop_id, category_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(category, field, value)
    db.commit()
    return CategoryOut.model_validate(category)


@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: uuid.UUID, access: Manager, db: Db) -> None:
    category = get_owned(db, Category, access.shop_id, category_id)
    used = select(Product.id).where(Product.shop_id == access.shop_id, Product.category_id == category.id)
    if db.scalar(used.limit(1)):
        raise HTTPException(409, "Move this category's products first, including archived ones")
    db.delete(category)
    db.commit()


@router.put("/{category_id}/products/order", status_code=204)
def reorder_products(category_id: uuid.UUID, body: OrderIn, access: Manager, db: Db) -> None:
    """Archived products are not part of the list."""
    category = get_owned(db, Category, access.shop_id, category_id)
    products = db.scalars(
        select(Product).where(
            Product.shop_id == access.shop_id, Product.category_id == category.id, Product.archived_at.is_(None)
        )
    )
    apply_order(list(products), body.ids)
    db.commit()
