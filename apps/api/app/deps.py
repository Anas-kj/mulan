import re
import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Db
from app.models import Membership, Role, User
from app.security import read_access_token

_bearer = HTTPBearer(auto_error=False)


def current_user(db: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> User:
    user_id = read_access_token(credentials.credentials) if credentials else None
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(401, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    return user


CurrentUser = Annotated[User, Depends(current_user)]


@dataclass(frozen=True)
class ShopAccess:
    """Proof of a verified membership. Endpoints take shop_id from here for every query."""

    shop_id: uuid.UUID
    user_id: uuid.UUID
    role: str


def _require(*roles: Role):
    def check(shop_id: uuid.UUID, user: CurrentUser, db: Db) -> ShopAccess:
        role = db.scalar(select(Membership.role).where(Membership.shop_id == shop_id, Membership.user_id == user.id))
        if role is None:  # same answer whether the shop is someone else's or does not exist
            raise HTTPException(404, "Shop not found")
        if role not in roles:
            raise HTTPException(403, "Your role does not allow this")
        return ShopAccess(shop_id=shop_id, user_id=user.id, role=role)

    return check


Owner = Annotated[ShopAccess, Depends(_require(Role.owner))]
Manager = Annotated[ShopAccess, Depends(_require(Role.owner, Role.manager))]
Member = Annotated[ShopAccess, Depends(_require(Role.owner, Role.manager, Role.cashier))]


def get_owned[T](db: Session, model: type[T], shop_id: uuid.UUID, row_id: uuid.UUID, *, lock: bool = False) -> T:
    """Load a row of this shop, or 404. Never load shop-owned rows by id alone."""
    query = select(model).where(model.shop_id == shop_id, model.id == row_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = db.scalar(query)
    if row is None:
        name = re.sub(r"(?<!^)(?=[A-Z])", " ", model.__name__).capitalize()
        raise HTTPException(404, f"{name} not found")
    return row
