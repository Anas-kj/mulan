import uuid
from datetime import timedelta

from fastapi import APIRouter, HTTPException
from sqlalchemy import select, update

from app.config import get_settings
from app.db import Db
from app.deps import CurrentUser
from app.models import Membership, RefreshToken, Shop, User, utcnow
from app.schemas import LoginIn, MeOut, MyShopOut, RefreshIn, RegisterIn, TokensOut, UserOut
from app.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_tokens(db: Db, user_id: uuid.UUID, family_id: uuid.UUID) -> TokensOut:
    settings = get_settings()
    refresh_token = new_refresh_token()
    db.add(
        RefreshToken(
            user_id=user_id,
            family_id=family_id,
            token_hash=hash_refresh_token(refresh_token),
            expires_at=utcnow() + timedelta(days=settings.refresh_token_days),
        )
    )
    return TokensOut(
        access_token=create_access_token(user_id),
        refresh_token=refresh_token,
        expires_in=settings.access_token_minutes * 60,
    )


def _revoke_family(db: Db, family_id: uuid.UUID) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


@router.post("/register", status_code=201)
def register(body: RegisterIn, db: Db) -> UserOut:
    if db.scalar(select(User.id).where(User.email == body.email)):
        raise HTTPException(409, "An account with this email already exists")
    user = User(email=body.email, name=body.name, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    return UserOut.model_validate(user)


@router.post("/login")
def login(body: LoginIn, db: Db) -> TokensOut:
    user = db.scalar(select(User).where(User.email == body.email))
    if not verify_password(body.password, user.password_hash if user else None):
        raise HTTPException(401, "Wrong email or password")
    tokens = _issue_tokens(db, user.id, family_id=uuid.uuid4())
    db.commit()
    return tokens


@router.post("/refresh")
def refresh(body: RefreshIn, db: Db) -> TokensOut:
    """Each refresh token works once. Reusing an old one means it leaked, so the whole login is revoked."""
    invalid = HTTPException(401, "Session expired, please log in again")
    found = db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == hash_refresh_token(body.refresh_token))
        .with_for_update()
    )
    if found is None or found.expires_at <= utcnow():
        raise invalid
    if found.revoked_at is not None:
        _revoke_family(db, found.family_id)
        db.commit()
        raise invalid
    found.revoked_at = utcnow()
    tokens = _issue_tokens(db, found.user_id, found.family_id)
    db.commit()
    return tokens


@router.post("/logout", status_code=204)
def logout(body: RefreshIn, db: Db) -> None:
    family_id = db.scalar(
        select(RefreshToken.family_id).where(RefreshToken.token_hash == hash_refresh_token(body.refresh_token))
    )
    if family_id:
        _revoke_family(db, family_id)
        db.commit()


@router.get("/me")
def me(user: CurrentUser, db: Db) -> MeOut:
    rows = db.execute(
        select(Shop, Membership.role)
        .join(Membership, Membership.shop_id == Shop.id)
        .where(Membership.user_id == user.id)
        .order_by(Shop.name, Shop.id)
    )
    shops = [MyShopOut(shop_id=s.id, shop_name=s.name, shop_slug=s.slug, role=role) for s, role in rows]
    return MeOut(id=user.id, email=user.email, name=user.name, shops=shops)
