import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db import Db
from app.deps import get_owned
from app.hours import is_open
from app.menu import branch_exceptions, groups_by_product, options_by_group
from app.models import Branch, Category, OptionGroup, Product, Shop, ShopStatus, utcnow
from app.pricing import branch_price
from app.schemas import (
    OptionOut,
    PublicBranch,
    PublicCategory,
    PublicMenu,
    PublicOptionGroup,
    PublicProduct,
    PublicShop,
)

router = APIRouter(prefix="/public", tags=["public"])


def _branch(shop: Shop, branch: Branch) -> PublicBranch:
    open_now = is_open(branch.opening_hours, shop.timezone, utcnow())
    return PublicBranch(
        id=branch.id,
        name=branch.name,
        address=branch.address,
        latitude=branch.latitude,
        longitude=branch.longitude,
        opening_hours=branch.opening_hours,
        is_open=open_now,
        orders_paused=branch.orders_paused,
        accepting_orders=open_now and not branch.orders_paused,
    )


@router.get("/shops/{slug}/menu")
def read_menu(slug: str, db: Db, branch_id: uuid.UUID | None = None) -> PublicMenu:
    """Without branch_id, uses the shop's first branch. A shop with no branch yet shows base prices."""
    shop = None
    if "\x00" not in slug:
        shop = db.scalar(select(Shop).where(Shop.slug == slug, Shop.status == ShopStatus.active))
    if shop is None:
        raise HTTPException(404, "Shop not found")
    if branch_id:
        branch = get_owned(db, Branch, shop.id, branch_id)
    else:
        branch = db.scalar(
            select(Branch).where(Branch.shop_id == shop.id).order_by(Branch.created_at, Branch.id).limit(1)
        )

    exceptions = branch_exceptions(db, shop.id, branch.id) if branch else {}
    groups = groups_by_product(db, shop.id)
    options = options_by_group(db, shop.id)

    def group_out(group: OptionGroup) -> PublicOptionGroup:
        return PublicOptionGroup(
            id=group.id,
            name=group.name,
            min_select=group.min_select,
            max_select=group.max_select,
            options=[OptionOut.model_validate(o) for o in options.get(group.id, [])],
        )

    def product_out(product: Product) -> PublicProduct:
        exception = exceptions.get(product.id)
        return PublicProduct(
            id=product.id,
            name=product.name,
            description=product.description,
            image_url=product.image_url,
            price_sen=branch_price(product, exception),
            sold_out=exception.sold_out if exception else False,
            option_groups=[group_out(g) for g in groups.get(product.id, [])],
        )

    products_by_category: dict[uuid.UUID, list[PublicProduct]] = {}
    for product in db.scalars(
        select(Product)
        .where(Product.shop_id == shop.id, Product.archived_at.is_(None))
        .order_by(Product.sort_order, Product.created_at, Product.id)
    ):
        products_by_category.setdefault(product.category_id, []).append(product_out(product))

    categories = db.scalars(
        select(Category)
        .where(Category.shop_id == shop.id)
        .order_by(Category.sort_order, Category.created_at, Category.id)
    )
    return PublicMenu(
        shop=PublicShop.model_validate(shop),
        branch=_branch(shop, branch) if branch else None,
        categories=[
            PublicCategory(id=c.id, name=c.name, products=products_by_category[c.id])
            for c in categories
            if c.id in products_by_category
        ],
    )
