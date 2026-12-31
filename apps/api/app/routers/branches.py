import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db import Db
from app.deps import Manager, Member, get_owned
from app.models import Branch, Order
from app.schemas import BranchCreate, BranchOut, BranchUpdate, OpeningHours, OrdersPausedIn

router = APIRouter(prefix="/shops/{shop_id}/branches", tags=["branches"])


@router.get("")
def list_branches(access: Member, db: Db) -> list[BranchOut]:
    rows = db.scalars(
        select(Branch).where(Branch.shop_id == access.shop_id).order_by(Branch.created_at, Branch.id)
    )
    return [BranchOut.model_validate(b) for b in rows]


@router.post("", status_code=201)
def create_branch(body: BranchCreate, access: Manager, db: Db) -> BranchOut:
    branch = Branch(shop_id=access.shop_id, **body.model_dump())
    db.add(branch)
    db.commit()
    return BranchOut.model_validate(branch)


@router.get("/{branch_id}")
def read_branch(branch_id: uuid.UUID, access: Member, db: Db) -> BranchOut:
    return BranchOut.model_validate(get_owned(db, Branch, access.shop_id, branch_id))


@router.patch("/{branch_id}")
def update_branch(branch_id: uuid.UUID, body: BranchUpdate, access: Manager, db: Db) -> BranchOut:
    branch = get_owned(db, Branch, access.shop_id, branch_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(branch, field, value)
    db.commit()
    return BranchOut.model_validate(branch)


@router.delete("/{branch_id}", status_code=204)
def delete_branch(branch_id: uuid.UUID, access: Manager, db: Db) -> None:
    branch = get_owned(db, Branch, access.shop_id, branch_id)
    if db.scalar(select(Order.id).where(Order.shop_id == access.shop_id, Order.branch_id == branch.id).limit(1)):
        raise HTTPException(409, "This branch has orders, so it cannot be deleted")
    db.delete(branch)
    db.commit()


@router.put("/{branch_id}/opening-hours")
def set_opening_hours(branch_id: uuid.UUID, body: OpeningHours, access: Manager, db: Db) -> BranchOut:
    branch = get_owned(db, Branch, access.shop_id, branch_id)
    branch.opening_hours = body.model_dump()
    db.commit()
    return BranchOut.model_validate(branch)


@router.put("/{branch_id}/orders-paused")
def set_orders_paused(branch_id: uuid.UUID, body: OrdersPausedIn, access: Manager, db: Db) -> BranchOut:
    branch = get_owned(db, Branch, access.shop_id, branch_id)
    branch.orders_paused = body.orders_paused
    db.commit()
    return BranchOut.model_validate(branch)
