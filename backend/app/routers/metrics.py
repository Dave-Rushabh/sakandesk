"""What the AI costs, from the ai_runs table."""

from fastapi import APIRouter
from sqlalchemy import func, select

from app.config import get_settings
from app.db import SessionDep
from app.models import AIRun
from app.schemas import CostReportOut, ModelCostOut
from app.security import CostReader
from app.services.claude_client import spent_today

router = APIRouter(prefix="/api/metrics", tags=["metrics"])


@router.get("/cost")
def cost_report(session: SessionDep, _staff: CostReader) -> CostReportOut:
    query = (
        select(
            AIRun.model,
            AIRun.purpose,
            func.count(),
            func.sum(AIRun.input_tokens),
            func.sum(AIRun.output_tokens),
            func.sum(AIRun.cache_read_tokens),
            func.sum(AIRun.cost_usd),
            func.avg(AIRun.latency_ms),
        )
        .group_by(AIRun.model, AIRun.purpose)
        .order_by(AIRun.model, AIRun.purpose)
    )
    rows = []
    for model, purpose, calls, tokens_in, tokens_out, cached, cost, latency in session.execute(
        query
    ):
        rows.append(
            ModelCostOut(
                model=model,
                purpose=purpose,
                calls=calls,
                input_tokens=tokens_in,
                output_tokens=tokens_out,
                cache_read_tokens=cached,
                cost_usd=cost,
                average_latency_ms=round(latency),
            )
        )
    settings = get_settings()
    return CostReportOut(
        daily_budget_usd=settings.daily_budget_usd,
        spent_today_usd=spent_today(session),
        total_usd=sum(row.cost_usd for row in rows),
        rows=rows,
    )
