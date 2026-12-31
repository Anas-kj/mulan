from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.routers import (
    auth,
    branch_products,
    branches,
    categories,
    option_groups,
    products,
    public,
    shops,
    staff,
)

app = FastAPI(title="Ordering platform API")
for module in (
    auth, shops, staff, branches, categories, products, option_groups, branch_products, public,
):
    app.include_router(module.router)

# restrict, foreign key, unique. Anything else is a bug and should surface as a 500.
_CONFLICTS = {"23001", "23503", "23505"}


@app.exception_handler(IntegrityError)
def on_integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
    """Safety net for races: endpoints check first and give a clearer message when they can."""
    if getattr(exc.orig, "sqlstate", None) in _CONFLICTS:
        return JSONResponse({"detail": "This conflicts with existing data"}, status_code=409)
    raise exc
