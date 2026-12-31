import os

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from psycopg import sql
from sqlalchemy import make_url, text
from sqlalchemy.orm import Session

from app.config import get_settings

_test_url = get_settings().test_database_url
if not _test_url or not (make_url(_test_url).database or "").endswith("_test"):
    raise RuntimeError("Set TEST_DATABASE_URL to a database whose name ends in _test: tests wipe it")

# Parallel workers (pytest -n 4) each get their own database.
if _worker := os.environ.get("PYTEST_XDIST_WORKER"):
    _parsed = make_url(_test_url)
    _name = _parsed.database.removesuffix("_test") + f"_{_worker}_test"
    _test_url = _parsed.set(database=_name).render_as_string(hide_password=False)

# From here on, everything (app and Alembic) talks to the test database.
os.environ["DATABASE_URL"] = _test_url
get_settings.cache_clear()

from app.db import Base, get_engine  # noqa: E402
from app.main import app  # noqa: E402
from tests.helpers import make_shop  # noqa: E402


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config("alembic.ini")


@pytest.fixture(scope="session", autouse=True)
def database(alembic_config):
    """Build the test database through the real migrations."""
    url = make_url(_test_url)
    admin = url.set(drivername="postgresql", database="postgres").render_as_string(hide_password=False)
    with psycopg.connect(admin, autocommit=True) as conn:
        name = sql.Identifier(url.database)
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
        conn.execute(sql.SQL("CREATE DATABASE {}").format(name))
    command.upgrade(alembic_config, "head")
    yield
    get_engine().dispose()


@pytest.fixture(autouse=True)
def clean_tables(database):
    yield
    names = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    if names:
        with get_engine().begin() as conn:
            conn.execute(text(f"TRUNCATE {names} CASCADE"))


@pytest.fixture
def db(database):
    with Session(get_engine(), expire_on_commit=False) as session:
        yield session


@pytest.fixture
def client(database):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def shop_a(client, db):
    return make_shop(client, db, "shop-a")


@pytest.fixture
def shop_b(client, db):
    return make_shop(client, db, "shop-b")
