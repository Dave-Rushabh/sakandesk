"""The app starts here. Node equivalent: server.js / app.js.

Run it:  uvicorn app.main:app --reload     (like: nodemon server.js)
Then open http://localhost:8000/docs to try every endpoint in the browser.
"""

from contextlib import asynccontextmanager

from anthropic import APIError
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse

from app import models  # noqa: F401  (importing it registers the tables)
from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.routers import drafts, metrics, tickets
from app.security import require_service_key
from app.seed import seed
from app.services.claude_client import AIResponseError, BudgetExceededError


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Code before `yield` runs at start-up, and code after it runs at shutdown."""
    # Creates missing tables only. Step 4 of the learning path replaces this with migrations.
    Base.metadata.create_all(engine)
    if get_settings().seed_demo_data:
        with SessionLocal() as session:
            seed(session)
    yield


app = FastAPI(title="SakanDesk API", version="0.1.0", lifespan=lifespan)

# Every route in these files needs the service key. Like app.use("/api", requireKey, router).
protected = [Depends(require_service_key)]
app.include_router(tickets.router, dependencies=protected)
app.include_router(drafts.router, dependencies=protected)
app.include_router(metrics.router, dependencies=protected)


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
