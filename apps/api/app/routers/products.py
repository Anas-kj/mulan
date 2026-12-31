import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select

from app.db import Db
from app.deps import Manager, Member, get_owned
from app.menu import groups_by_product, next_sort_order
from app.models import Category, OptionGroup, Product, ProductOptionGroup, utcnow
from app.schemas import ProductCreate, ProductOptionGroupsIn, ProductOut, ProductUpdate

router = APIRouter(prefix="/shops/{shop_id}/products", tags=["products"])


def _out(product: Product, group_ids: list[uuid.UUID]) -> ProductOut:
    columns = {c.key: getattr(product, c.key) for c in Product.__table__.c}
    return ProductOut(**{k: v for k, v in columns.items() if k in ProductOut.model_fields}, option_group_ids=group_ids)


def _out_one(db: Db, product: Product) -> ProductOut:
    ids = db.scalars(
        select(ProductOptionGroup.option_group_id)
        .where(ProductOptionGroup.shop_id == product.shop_id, ProductOptionGroup.product_id == product.id)
        .order_by(ProductOptionGroup.sort_order)
    )
    return _out(product, list(ids))


def _end_of_category(db: Db, category: Category) -> int:
    return next_sort_order(db, Product, Product.shop_id == category.shop_id, Product.category_id == category.id)


@router.get("")
def list_products(access: Member, db: Db, include_archived: bool = False) -> list[ProductOut]:
    query = (
        select(Product)
        .join(Category, Category.id == Product.category_id)
        .where(Product.shop_id == access.shop_id)
        .order_by(Category.sort_order, Category.created_at, Category.id)
        .order_by(Product.sort_order, Product.created_at, Product.id)
    )
    if not include_archived:
        query = query.where(Product.archived_at.is_(None))
    groups = groups_by_product(db, access.shop_id)
    return [_out(p, [g.id for g in groups.get(p.id, [])]) for p in db.scalars(query)]


@router.post("", status_code=201)
def create_product(body: ProductCreate, access: Manager, db: Db) -> ProductOut:
    category = get_owned(db, Category, access.shop_id, body.category_id)
    product = Product(shop_id=access.shop_id, sort_order=_end_of_category(db, category), **body.model_dump())
    db.add(product)
    db.commit()
    return _out(product, [])


@router.get("/{product_id}")
def read_product(product_id: uuid.UUID, access: Member, db: Db) -> ProductOut:
    return _out_one(db, get_owned(db, Product, access.shop_id, product_id))


@router.patch("/{product_id}")
def update_product(product_id: uuid.UUID, body: ProductUpdate, access: Manager, db: Db) -> ProductOut:
    product = get_owned(db, Product, access.shop_id, product_id)
    changes = body.model_dump(exclude_unset=True)
    if changes.get("category_id", product.category_id) != product.category_id:
        category = get_owned(db, Category, access.shop_id, changes["category_id"])
        product.sort_order = _end_of_category(db, category)
    for field, value in changes.items():
        setattr(product, field, value)
    db.commit()
    return _out_one(db, product)


@router.delete("/{product_id}", status_code=204)
def archive_product(product_id: uuid.UUID, access: Manager, db: Db) -> None:
    """Products are archived, never deleted, so past orders keep their link."""
    product = get_owned(db, Product, access.shop_id, product_id)
    if product.archived_at is None:
        product.archived_at = utcnow()
        db.commit()


@router.put("/{product_id}/option-groups")
def set_option_groups(product_id: uuid.UUID, body: ProductOptionGroupsIn, access: Manager, db: Db) -> ProductOut:
    """Attach, detach and reorder in one call."""
    ids = body.option_group_ids
    if len(set(ids)) != len(ids):
        raise HTTPException(422, "List each option group once")
    # Locked so that two simultaneous edits replace the list one after the other.
    product = get_owned(db, Product, access.shop_id, product_id, lock=True)
    for group_id in ids:
        get_owned(db, OptionGroup, access.shop_id, group_id)
    db.execute(
        delete(ProductOptionGroup).where(
            ProductOptionGroup.shop_id == access.shop_id, ProductOptionGroup.product_id == product.id
        )
    )
    db.add_all(
        ProductOptionGroup(shop_id=access.shop_id, product_id=product.id, option_group_id=group_id, sort_order=position)
        for position, group_id in enumerate(ids)
    )
    db.commit()
    return _out(product, ids)
