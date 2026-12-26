"""The app starts here. Node equivalent: server.js / app.js.

Run it:  uvicorn app.main:app --reload     (like: nodemon server.js)
Then open http://localhost:8000/docs to try every endpoint in the browser.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from anthropic import APIError
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.db import SessionLocal
from app.routers import auth, drafts, history, imports, intake, metrics, staff, tickets
from app.security import require_service_key
from app.seed import seed
from app.services.claude_client import AIResponseError, BudgetExceededError


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Code before `yield` runs at start-up, and code after it runs at shutdown."""
    # Bring the database up to date. Like `prisma migrate deploy`.
    command.upgrade(Config(Path(__file__).parent.parent / "alembic.ini"), "head")
    if get_settings().seed_demo_data:
        with SessionLocal() as session:
            seed(session)
    yield


in_production = get_settings().environment == "production"
app = FastAPI(
    title="SakanDesk API",
    version="0.2.0",
    lifespan=lifespan,
    # The page at /docs is helpful for us, and for an attacker. Only developers get it.
    openapi_url=None if in_production else "/openapi.json",
)

# Every route in these files needs the service key. Like app.use("/api", requireKey, router).
protected = [Depends(require_service_key)]
for module in (auth, tickets, drafts, history, metrics, staff, imports):
    app.include_router(module.router, dependencies=protected)
app.include_router(intake.router)  # Has its own key, for the property company's website.


@app.get("/health")
def health() -> dict[str, str]:
    """AWS and Docker call this to see whether the app is running."""
    return {"status": "ok"}


# Turn our own errors into clear HTTP answers, like Express error middleware.
@app.exception_handler(BudgetExceededError)
def budget_exceeded(_request, error: BudgetExceededError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=429)


@app.exception_handler(AIResponseError)
@app.exception_handler(APIError)
def ai_failed(_request, _error) -> JSONResponse:
    return JSONResponse({"detail": "The AI service had a problem. Try again."}, status_code=502)
