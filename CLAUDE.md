# Ordering platform

Multi-tenant ordering for cafés, tea shops and restaurants in Malaysia. One customer app serves many shops.

- `apps/customer`: React demo with hardcoded data. Do not change it during the backend phase.
- `apps/api`: FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, PostgreSQL. One app, no microservices.

## Rules

1. Every shop-owned row has `shop_id`. Get the shop from the user's verified membership, never from the request body alone. Use database constraints (composite foreign keys on `shop_id, id`) so a row cannot reference another shop's row.
2. Accessing another shop's data returns 404.
3. Money is an integer in sen (`*_sen` columns). Never use floats.
4. The server calculates every price. Never trust a price sent by a client.
5. Option groups are reusable across products, with `min_select`, `max_select`, sort order and a price change per option. Do not hardcode concepts such as sugar or size.
6. Shop differences live in data, never in code.
7. Store times in UTC. Shop timezone defaults to `Asia/Kuala_Lumpur`.
8. Hash passwords with Argon2. Keep secrets in environment variables and keep `.env.example` current.
9. Archive products instead of deleting them.

Permissions. Owner: everything. Manager: menu and branches. Cashier: read the menu (and branches), toggle sold out. A member whose role is too low gets 403; a non-member gets 404.

Working style: small steps, commit after each one passes its tests. Do not add features that were not asked for; suggest them instead.

## Commands (run in `apps/api`)

First time:

    python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
    cp .env.example .env          # then replace every change-me
    docker compose up -d --wait

Run: `.venv/bin/uvicorn app.main:app --reload` (docs at http://127.0.0.1:8000/docs)

Test: `.venv/bin/pytest -n 4` (needs Postgres running; each worker wipes only its own `_test` database). Without `-n 4` it runs one test at a time.

Migrate: `.venv/bin/alembic upgrade head`
New migration: `.venv/bin/alembic revision --autogenerate -m "what changed"`, then read it before committing.

Seed: `.venv/bin/python -m app.seed` (skips shops that already exist)

## Adding a shop endpoint

- Put it under `/shops/{shop_id}/...` and take the `Member`, `Manager` or `Owner` dependency from `app/deps.py`. Use its `shop_id` for every query.
- Add it to `ROUTES` in `tests/test_access.py`. A test fails if a shop route is missing there.
