from datetime import timedelta

import jwt
import pytest
from sqlalchemy import select, update

from app.config import get_settings
from app.models import RefreshToken, User, utcnow

ACCOUNT = {"email": "aisyah@example.com", "name": "Aisyah", "password": "correct horse"}


@pytest.fixture
def login(client):
    assert client.post("/auth/register", json=ACCOUNT).status_code == 201

    def _login(**changes):
        return client.post("/auth/login", json={"email": ACCOUNT["email"], "password": ACCOUNT["password"], **changes})

    return _login


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_hashes_password_with_argon2_and_never_returns_it(client, db):
    response = client.post("/auth/register", json=ACCOUNT)
    assert response.status_code == 201
    assert set(response.json()) == {"id", "email", "name"}
    assert db.scalar(select(User.password_hash)).startswith("$argon2id$")


def test_email_is_unique_ignoring_case(client, login):
    assert client.post("/auth/register", json=ACCOUNT | {"email": "AISYAH@Example.com"}).status_code == 409
    assert login(email="Aisyah@EXAMPLE.com").status_code == 200


@pytest.mark.parametrize("change", [{"password": "short"}, {"email": "nope"}, {"name": "  "}, {"role": "owner"}])
def test_register_validation(client, change):
    assert client.post("/auth/register", json=ACCOUNT | change).status_code == 422


def test_login_failures_look_the_same(login):
    wrong, unknown = login(password="wrong password"), login(email="nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_me(client, login):
    response = client.get("/auth/me", headers=bearer(login().json()["access_token"]))
    assert response.status_code == 200
    assert response.json()["email"] == ACCOUNT["email"]
    assert response.json()["shops"] == []


def test_me_rejects_missing_forged_and_expired_tokens(client, login, db):
    user_id = str(db.scalar(select(User.id)))
    now, secret = utcnow(), get_settings().jwt_secret
    later = now + timedelta(hours=1)
    bad = [
        "garbage",
        login().json()["refresh_token"],
        jwt.encode({"sub": user_id, "exp": later}, "x" * 40, algorithm="HS256"),
        jwt.encode({"sub": user_id, "exp": later}, None, algorithm="none"),
        jwt.encode({"sub": user_id, "exp": now - timedelta(seconds=1)}, secret, algorithm="HS256"),
        jwt.encode({"sub": user_id}, secret, algorithm="HS256"),
    ]
    assert client.get("/auth/me").status_code == 401
    for token in bad:
        assert client.get("/auth/me", headers=bearer(token)).status_code == 401, token


def test_refresh_rotates_and_reuse_revokes_the_login(client, login):
    first = login().json()["refresh_token"]
    second = client.post("/auth/refresh", json={"refresh_token": first}).json()["refresh_token"]
    assert second != first
    assert client.post("/auth/refresh", json={"refresh_token": first}).status_code == 401
    assert client.post("/auth/refresh", json={"refresh_token": second}).status_code == 401


def test_refresh_token_expires_and_is_stored_hashed(client, login, db):
    token = login().json()["refresh_token"]
    assert db.scalar(select(RefreshToken.token_hash)) != token
    db.execute(update(RefreshToken).values(expires_at=utcnow()))
    db.commit()
    assert client.post("/auth/refresh", json={"refresh_token": token}).status_code == 401


def test_logout_ends_only_that_login(client, login):
    phone, laptop = login().json()["refresh_token"], login().json()["refresh_token"]
    assert client.post("/auth/logout", json={"refresh_token": phone}).status_code == 204
    assert client.post("/auth/refresh", json={"refresh_token": phone}).status_code == 401
    assert client.post("/auth/refresh", json={"refresh_token": laptop}).status_code == 200
    assert client.post("/auth/logout", json={"refresh_token": "unknown"}).status_code == 204
