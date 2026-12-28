"""The one place that knows about the Claude client, its cost and our budget."""

import time
from datetime import UTC, datetime
from functools import lru_cache

from anthropic import Anthropic
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AIRun


class BudgetExceededError(Exception):
    """Today's spending limit has been reached."""


class AIResponseError(Exception):
    """Claude answered, but not with something we can use."""


# US dollars per million tokens: (input, output, cache write for 5 minutes, cache read).
# Checked 26 December 2026: https://platform.claude.com/docs/en/about-claude/pricing
# The Haiku price is for prompts up to 100,000 tokens. Ours are far smaller.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),
    "claude-sonnet-5-6": (2.00, 10.00, 2.50, 0.10),
}


@lru_cache
def get_client() -> Anthropic:
    key = get_settings().anthropic_api_key.get_secret_value()
    return Anthropic(api_key=key, timeout=60, max_retries=2)


def calculate_cost(
    model: str, input_tokens: int, output_tokens: int, cache_write: int = 0, cache_read: int = 0
) -> float:
    if model not in PRICES:
        raise ValueError(f"No price for {model}. Add it to PRICES in claude_client.py.")
    input_price, output_price, write_price, read_price = PRICES[model]  # like JS destructuring
    total = (
        input_tokens * input_price
        + output_tokens * output_price
        + cache_write * write_price
        + cache_read * read_price
    )
    return total / 1_000_000


def spent_today(session: Session) -> float:
    midnight = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    query = select(func.coalesce(func.sum(AIRun.cost_usd), 0.0)).where(AIRun.created_at >= midnight)
    return float(session.scalar(query))


def limit_reached(session: Session) -> bool:
    """One limit for the whole app: staff and tenants share it."""
    return spent_today(session) >= get_settings().daily_budget_usd


def check_before_call(session: Session, model: str) -> None:
    """Refuse a call that we can't price or can't afford."""
    if model not in PRICES:
        raise ValueError(f"No price for {model}. Add it to PRICES in claude_client.py.")
    if limit_reached(session):
        raise BudgetExceededError("Today's AI budget is used up. It resets at midnight UTC.")


def record_run(
    session: Session, *, ticket_id: int | None, purpose: str, model: str, response, started: float
) -> None:
    """Save what one call cost. Arguments after `*` must be passed by name."""
    usage = response.usage
    cache_write = usage.cache_creation_input_tokens or 0
    cache_read = usage.cache_read_input_tokens or 0
    session.add(
        AIRun(
            ticket_id=ticket_id,
            purpose=purpose,
            model=model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_read_tokens=cache_read,
            cache_write_tokens=cache_write,
            cost_usd=calculate_cost(
                model, usage.input_tokens, usage.output_tokens, cache_write, cache_read
            ),
            latency_ms=round((time.perf_counter() - started) * 1000),
            stop_reason=response.stop_reason,
        )
    )
    # Commit now: the money is spent even if a later step fails.
    session.commit()
