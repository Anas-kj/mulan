import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.db import Db
from app.deps import Owner, get_owned
from app.models import Membership, Role, Shop, User
from app.schemas import StaffAdd, StaffOut, StaffUpdate

router = APIRouter(prefix="/shops/{shop_id}/staff", tags=["staff"])


def _out(membership: Membership, user: User) -> StaffOut:
    return StaffOut(
        id=membership.id, user_id=user.id, name=user.name, email=user.email, role=Role(membership.role)
    )


def _load_for_change(db: Db, access: Owner, member_id: uuid.UUID) -> Membership:
    """Lock the shop first, so two owners cannot remove each other at the same moment."""
    db.execute(select(Shop.id).where(Shop.id == access.shop_id).with_for_update())
    return get_owned(db, Membership, access.shop_id, member_id, lock=True)


def _keep_an_owner(db: Db, membership: Membership) -> None:
    """Call before taking the owner role away from `membership`, with the shop locked."""
    if membership.role != Role.owner:
        return
    owners = db.scalar(
        select(func.count())
        .select_from(Membership)
        .where(Membership.shop_id == membership.shop_id, Membership.role == Role.owner)
    )
    if owners <= 1:
        raise HTTPException(409, "A shop must keep at least one owner")


@router.get("")
def list_staff(access: Owner, db: Db) -> list[StaffOut]:
    rows = db.execute(
        select(Membership, User)
        .join(User, User.id == Membership.user_id)
        .where(Membership.shop_id == access.shop_id)
        .order_by(Membership.created_at, Membership.id)
    )
    return [_out(membership, user) for membership, user in rows]


@router.post("", status_code=201)
def add_staff(body: StaffAdd, access: Owner, db: Db) -> StaffOut:
    user = db.scalar(select(User).where(User.email == body.email))
    if user is None:
        raise HTTPException(404, "No account uses this email. Ask them to register first")
    exists = select(Membership.id).where(Membership.shop_id == access.shop_id, Membership.user_id == user.id)
    if db.scalar(exists):
        raise HTTPException(409, "This person is already on the staff list")
    membership = Membership(shop_id=access.shop_id, user_id=user.id, role=body.role)
    db.add(membership)
    db.commit()
    return _out(membership, user)


@router.patch("/{member_id}")
def change_role(member_id: uuid.UUID, body: StaffUpdate, access: Owner, db: Db) -> StaffOut:
    membership = _load_for_change(db, access, member_id)
    if body.role != Role.owner:
        _keep_an_owner(db, membership)
    membership.role = body.role
    db.commit()
    return _out(membership, db.get(User, membership.user_id))


@router.delete("/{member_id}", status_code=204)
def remove_staff(member_id: uuid.UUID, access: Owner, db: Db) -> None:
    membership = _load_for_change(db, access, member_id)
    _keep_an_owner(db, membership)
    db.delete(membership)
    db.commit()
