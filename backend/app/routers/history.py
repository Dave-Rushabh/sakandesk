"""The action history, newest first. There is no way to change it, on purpose."""

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db import SessionDep
from app.models import Action, HistoryEvent, Ticket
from app.routers.tickets import PageNumber, PageSize, SearchText
from app.schemas import HistoryOut, Page
from app.security import HistoryReader
from app.services.directory import count, matches

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("")
def list_history(
    session: SessionDep,
    _staff: HistoryReader,
    q: SearchText = None,
    action: Action | None = None,
    page: PageNumber = 1,
    page_size: PageSize = 20,
) -> Page[HistoryOut]:
    query = matches(select(HistoryEvent), q, HistoryEvent.actor)
    if action:
        query = query.where(HistoryEvent.action == action)
    rows = session.scalars(
        query.options(selectinload(HistoryEvent.ticket).selectinload(Ticket.unit))
        .order_by(HistoryEvent.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return Page(items=rows.all(), total=count(session, query), page=page, page_size=page_size)
