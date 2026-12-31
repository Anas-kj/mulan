"""Menu queries shared by the staff and public endpoints."""

import uuid
from collections import defaultdict
from collections.abc import Sequence

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import BranchProduct, Option, OptionGroup, ProductOptionGroup


def next_sort_order(db: Session, model, *where) -> int:
    return db.scalar(select(func.coalesce(func.max(model.sort_order) + 1, 0)).where(*where))


def apply_order(rows: Sequence, ids: list[uuid.UUID]) -> None:
    """Set sort_order from a full list of ids. A partial list would leave the rest ambiguous."""
    by_id = {row.id: row for row in rows}
    if set(ids) - by_id.keys():
        raise HTTPException(404, "An item in the list was not found")
    if len(ids) != len(by_id) or len(set(ids)) != len(ids):
        raise HTTPException(422, "List every item exactly once")
    for position, row_id in enumerate(ids):
        by_id[row_id].sort_order = position


def options_by_group(db: Session, shop_id: uuid.UUID) -> dict[uuid.UUID, list[Option]]:
    result = defaultdict(list)
    query = select(Option).where(Option.shop_id == shop_id).order_by(Option.sort_order, Option.created_at, Option.id)
    for option in db.scalars(query):
        result[option.option_group_id].append(option)
    return result


def groups_by_product(db: Session, shop_id: uuid.UUID) -> dict[uuid.UUID, list[OptionGroup]]:
    result = defaultdict(list)
    query = (
        select(ProductOptionGroup.product_id, OptionGroup)
        .join(OptionGroup, OptionGroup.id == ProductOptionGroup.option_group_id)
        .where(ProductOptionGroup.shop_id == shop_id, OptionGroup.shop_id == shop_id)
        .order_by(ProductOptionGroup.sort_order, OptionGroup.sort_order, OptionGroup.id)
    )
    for product_id, group in db.execute(query):
        result[product_id].append(group)
    return result


def branch_exceptions(db: Session, shop_id: uuid.UUID, branch_id: uuid.UUID) -> dict[uuid.UUID, BranchProduct]:
    query = select(BranchProduct).where(BranchProduct.shop_id == shop_id, BranchProduct.branch_id == branch_id)
    return {row.product_id: row for row in db.scalars(query)}
