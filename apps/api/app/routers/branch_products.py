import uuid

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db import Db
from app.deps import Manager, Member, ShopAccess, get_owned
from app.menu import branch_exceptions
from app.models import Branch, BranchProduct, Category, Product
from app.pricing import branch_price
from app.schemas import BranchPriceIn, BranchProductOut, SoldOutIn

router = APIRouter(prefix="/shops/{shop_id}/branches/{branch_id}/products", tags=["branch menu"])


def _out(product: Product, exception: BranchProduct | None) -> BranchProductOut:
    return BranchProductOut(
        product_id=product.id,
        category_id=product.category_id,
        name=product.name,
        base_price_sen=product.base_price_sen,
        price_override_sen=exception.price_override_sen if exception else None,
        price_sen=branch_price(product, exception),
        sold_out=exception.sold_out if exception else False,
    )


def _save(db: Db, access: ShopAccess, branch_id: uuid.UUID, product_id: uuid.UUID, **values) -> BranchProductOut:
    """Upsert only the given column, so a price change and a sold-out toggle never undo each other."""
    branch = get_owned(db, Branch, access.shop_id, branch_id)
    product = get_owned(db, Product, access.shop_id, product_id)
    row = db.scalar(
        insert(BranchProduct)
        .values(shop_id=access.shop_id, branch_id=branch.id, product_id=product.id, **values)
        .on_conflict_do_update(index_elements=["branch_id", "product_id"], set_=values)
        .returning(BranchProduct)
    )
    db.commit()
    return _out(product, row)


@router.get("")
def list_branch_products(branch_id: uuid.UUID, access: Member, db: Db) -> list[BranchProductOut]:
    branch = get_owned(db, Branch, access.shop_id, branch_id)
    exceptions = branch_exceptions(db, access.shop_id, branch.id)
    products = db.scalars(
        select(Product)
        .join(Category, Category.id == Product.category_id)
        .where(Product.shop_id == access.shop_id, Product.archived_at.is_(None))
        .order_by(Category.sort_order, Category.created_at, Category.id)
        .order_by(Product.sort_order, Product.created_at, Product.id)
    )
    return [_out(p, exceptions.get(p.id)) for p in products]


@router.put("/{product_id}/price")
def set_branch_price(
    branch_id: uuid.UUID, product_id: uuid.UUID, body: BranchPriceIn, access: Manager, db: Db
) -> BranchProductOut:
    return _save(db, access, branch_id, product_id, price_override_sen=body.price_override_sen)


@router.put("/{product_id}/sold-out")
def set_sold_out(
    branch_id: uuid.UUID, product_id: uuid.UUID, body: SoldOutIn, access: Member, db: Db
) -> BranchProductOut:
    return _save(db, access, branch_id, product_id, sold_out=body.sold_out)
