import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db import Db
from app.deps import Manager, Member, get_owned
from app.menu import apply_order, next_sort_order, options_by_group
from app.models import Option, OptionGroup, ProductOptionGroup
from app.schemas import (
    OptionCreate,
    OptionGroupCreate,
    OptionGroupOut,
    OptionGroupUpdate,
    OptionOut,
    OptionUpdate,
    OrderIn,
)

router = APIRouter(prefix="/shops/{shop_id}/option-groups", tags=["option groups"])


def _options(db: Db, group: OptionGroup) -> list[Option]:
    query = select(Option).where(Option.shop_id == group.shop_id, Option.option_group_id == group.id)
    return list(db.scalars(query.order_by(Option.sort_order, Option.created_at, Option.id)))


def _out(group: OptionGroup, options: list[Option]) -> OptionGroupOut:
    return OptionGroupOut(
        id=group.id,
        name=group.name,
        min_select=group.min_select,
        max_select=group.max_select,
        sort_order=group.sort_order,
        options=[OptionOut.model_validate(o) for o in options],
    )


def _all(db: Db, shop_id: uuid.UUID) -> list[OptionGroup]:
    query = select(OptionGroup).where(OptionGroup.shop_id == shop_id)
    return list(db.scalars(query.order_by(OptionGroup.sort_order, OptionGroup.created_at, OptionGroup.id)))


def _list(db: Db, shop_id: uuid.UUID) -> list[OptionGroupOut]:
    options = options_by_group(db, shop_id)
    return [_out(group, options.get(group.id, [])) for group in _all(db, shop_id)]


def _check_rules(min_select: int, max_select: int, option_count: int) -> None:
    if min_select > max_select:
        raise HTTPException(422, "min_select cannot be more than max_select")
    if min_select > option_count:
        raise HTTPException(422, "min_select cannot be more than the number of options")


def _get_option(db: Db, group: OptionGroup, option_id: uuid.UUID) -> Option:
    option = get_owned(db, Option, group.shop_id, option_id)
    if option.option_group_id != group.id:
        raise HTTPException(404, "Option not found")
    return option


@router.get("")
def list_option_groups(access: Member, db: Db) -> list[OptionGroupOut]:
    return _list(db, access.shop_id)


@router.post("", status_code=201)
def create_option_group(body: OptionGroupCreate, access: Manager, db: Db) -> OptionGroupOut:
    _check_rules(body.min_select, body.max_select, len(body.options))
    group = OptionGroup(
        shop_id=access.shop_id,
        name=body.name,
        min_select=body.min_select,
        max_select=body.max_select,
        sort_order=next_sort_order(db, OptionGroup, OptionGroup.shop_id == access.shop_id),
    )
    db.add(group)
    db.flush()
    options = [
        Option(shop_id=access.shop_id, option_group_id=group.id, sort_order=position, **option.model_dump())
        for position, option in enumerate(body.options)
    ]
    db.add_all(options)
    db.commit()
    return _out(group, options)


@router.put("/order")
def reorder_option_groups(body: OrderIn, access: Manager, db: Db) -> list[OptionGroupOut]:
    apply_order(_all(db, access.shop_id), body.ids)
    db.commit()
    return _list(db, access.shop_id)


@router.get("/{group_id}")
def read_option_group(group_id: uuid.UUID, access: Member, db: Db) -> OptionGroupOut:
    group = get_owned(db, OptionGroup, access.shop_id, group_id)
    return _out(group, _options(db, group))


# Edits below lock the group, so min_select and the number of options are always checked together.


@router.patch("/{group_id}")
def update_option_group(group_id: uuid.UUID, body: OptionGroupUpdate, access: Manager, db: Db) -> OptionGroupOut:
    group = get_owned(db, OptionGroup, access.shop_id, group_id, lock=True)
    options = _options(db, group)
    changes = body.model_dump(exclude_unset=True)
    _check_rules(
        changes.get("min_select", group.min_select), changes.get("max_select", group.max_select), len(options)
    )
    for field, value in changes.items():
        setattr(group, field, value)
    db.commit()
    return _out(group, options)


@router.delete("/{group_id}", status_code=204)
def delete_option_group(group_id: uuid.UUID, access: Manager, db: Db) -> None:
    group = get_owned(db, OptionGroup, access.shop_id, group_id, lock=True)
    used = select(ProductOptionGroup.product_id).where(
        ProductOptionGroup.shop_id == access.shop_id, ProductOptionGroup.option_group_id == group.id
    )
    if db.scalar(used.limit(1)):
        raise HTTPException(409, "Detach this option group from its products first, including archived ones")
    db.delete(group)
    db.commit()


@router.post("/{group_id}/options", status_code=201)
def add_option(group_id: uuid.UUID, body: OptionCreate, access: Manager, db: Db) -> OptionOut:
    group = get_owned(db, OptionGroup, access.shop_id, group_id, lock=True)
    position = next_sort_order(db, Option, Option.shop_id == access.shop_id, Option.option_group_id == group.id)
    option = Option(shop_id=access.shop_id, option_group_id=group.id, sort_order=position, **body.model_dump())
    db.add(option)
    db.commit()
    return OptionOut.model_validate(option)


@router.put("/{group_id}/options/order")
def reorder_options(group_id: uuid.UUID, body: OrderIn, access: Manager, db: Db) -> OptionGroupOut:
    group = get_owned(db, OptionGroup, access.shop_id, group_id, lock=True)
    apply_order(_options(db, group), body.ids)
    db.commit()
    return _out(group, _options(db, group))


@router.patch("/{group_id}/options/{option_id}")
def update_option(
    group_id: uuid.UUID, option_id: uuid.UUID, body: OptionUpdate, access: Manager, db: Db
) -> OptionOut:
    group = get_owned(db, OptionGroup, access.shop_id, group_id)
    option = _get_option(db, group, option_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(option, field, value)
    db.commit()
    return OptionOut.model_validate(option)


@router.delete("/{group_id}/options/{option_id}", status_code=204)
def delete_option(group_id: uuid.UUID, option_id: uuid.UUID, access: Manager, db: Db) -> None:
    group = get_owned(db, OptionGroup, access.shop_id, group_id, lock=True)
    option = _get_option(db, group, option_id)
    remaining = len(_options(db, group)) - 1
    if remaining < max(group.min_select, 1):
        raise HTTPException(409, "Too few options would remain. Lower min_select or delete the group instead")
    db.delete(option)
    db.commit()
