"""Requests and homes. Node equivalent: an Express Router.

@router.get("") does the job of router.get("/", handler).
These are plain `def` functions, so FastAPI runs each one in a thread and a slow Claude call
doesn't block other people. Step 7 of the learning path compares this with async/await.
"""

import logging
from typing import Annotated, Literal

from anthropic import APIError
from fastapi import APIRouter, Header, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db import SessionDep, SessionFactoryDep
from app.models import (
    Action,
    Building,
    HistoryEvent,
    Lease,
    Staff,
    Ticket,
    TicketStatus,
    Unit,
    Urgency,
    utc_now,
)
from app.schemas import (
    Answer,
    BoardOut,
    BuildingView,
    HistoryOut,
    HomeOut,
    MessageText,
    Page,
    Question,
    TicketCreate,
    TicketDetailOut,
)
from app.security import RequestHandler, find_session
from app.services import chat, directory
from app.services.ask import ask
from app.services.claude_client import AIResponseError, BudgetExceededError
from app.services.drafting import create_draft
from app.services.history import record
from app.services.live import latest_change, live_stream
from app.services.triage import triage_text

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["requests"])

SearchText = Annotated[str | None, Query(max_length=100)]
PageNumber = Annotated[int, Query(ge=1, le=10_000)]
PageSize = Annotated[int, Query(ge=1, le=50)]


def get_ticket_or_404(session: Session, ticket_id: int) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket


def apply_triage(session: Session, ticket: Ticket, staff: Staff | None = None) -> None:
    result = triage_text(session, ticket.text, ticket_id=ticket.id)
    # model_dump() turns the Pydantic object into a dict, and setattr is ticket[key] = value.
    for field, value in result.model_dump().items():
        setattr(ticket, field, value)
    ticket.status = TicketStatus.TRIAGED
    record(session, Action.REQUEST_SORTED, staff=staff, ticket=ticket, urgency=result.urgency)
    session.commit()


def triage_or_leave_new(session: Session, ticket: Ticket, staff: Staff | None = None) -> None:
    """The request is already saved, so an AI problem can never lose it."""
    try:
        apply_triage(session, ticket, staff)
    except APIError, AIResponseError, BudgetExceededError:
        logger.exception("Sorting failed for ticket %s. It stays 'new' for staff.", ticket.id)


# ---- Homes -------------------------------------------------------------------------


@router.get("/homes")
def search_homes(
    session: SessionDep,
    _staff: RequestHandler,
    q: SearchText = None,
    page: PageNumber = 1,
    page_size: PageSize = 10,
) -> Page[HomeOut]:
    query = directory.find_homes(q)
    rows = session.scalars(
        query.options(
            selectinload(Unit.building),
            selectinload(Unit.leases.and_(directory.current_lease())).selectinload(Lease.tenant),
        )
        .order_by(Unit.building_id, Unit.floor, Unit.number)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = [
        HomeOut(
            id=unit.id,
            floor=unit.floor,
            number=unit.number,
            building=unit.building,
            tenant_name=unit.leases[0].tenant.name,
        )
        for unit in rows
    ]
    return Page(items=items, total=directory.count(session, query), page=page, page_size=page_size)


@router.get("/buildings/{building_id}")
def get_building(building_id: int, session: SessionDep, _staff: RequestHandler) -> BuildingView:
    building = session.get(Building, building_id)
    if building is None:
        raise HTTPException(404, "Building not found")
    return directory.view_building(session, building)


# ---- Requests ----------------------------------------------------------------------


@router.get("/tickets")
def board(
    session: SessionDep,
    _staff: RequestHandler,
    q: SearchText = None,
    state: Literal["open", "answered"] = "open",
    urgency: Urgency | None = None,
    page: PageNumber = 1,
    page_size: PageSize = 10,
) -> BoardOut:
    """Parameters that aren't in the path become the query string: ?q=leak&urgency=high"""
    found = directory.find_tickets(q, answered=state == "answered")
    per_urgency = session.execute(
        found.with_only_columns(Ticket.urgency, func.count()).group_by(Ticket.urgency)
    )
    counts = {level: number for level, number in per_urgency if level}
    if urgency:
        found = found.where(Ticket.urgency == urgency)

    order = [directory.URGENCY_RANK] if state == "open" else []
    rows = session.scalars(
        found.options(*directory.with_places)
        .order_by(*order, Ticket.created_at.desc(), Ticket.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    waiting = session.scalar(
        directory.find_tickets(None).with_only_columns(func.count(Ticket.unit_id.distinct()))
    )
    return BoardOut(
        items=rows.all(),
        total=directory.count(session, found),
        page=page,
        page_size=page_size,
        homes_waiting=waiting,
        counts={level: counts.get(level, 0) for level in Urgency},
        skyline=directory.skyline(session, found),
    )


@router.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int, session: SessionDep, _staff: RequestHandler) -> TicketDetailOut:
    return get_ticket_or_404(session, ticket_id)


@router.get("/tickets/{ticket_id}/history")
def ticket_history(ticket_id: int, session: SessionDep, _staff: RequestHandler) -> list[HistoryOut]:
    get_ticket_or_404(session, ticket_id)
    return session.scalars(
        select(HistoryEvent).where(HistoryEvent.ticket_id == ticket_id).order_by(HistoryEvent.id)
    ).all()


@router.post("/tickets", status_code=201)
def create_ticket(
    body: TicketCreate, session: SessionDep, staff: RequestHandler
) -> TicketDetailOut:
    lease = session.scalar(
        select(Lease).where(Lease.unit_id == body.unit_id, directory.current_lease())
    )
    if lease is None:
        raise HTTPException(404, "No tenant lives in this unit")
    ticket = Ticket(tenant_id=lease.tenant_id, unit_id=body.unit_id, text=body.text)
    session.add(ticket)
    session.flush()  # Gives the ticket its id without finishing the transaction.
    record(session, Action.REQUEST_RECEIVED, staff=staff, ticket=ticket, source=ticket.source)
    session.commit()
    triage_or_leave_new(session, ticket, staff)
    return ticket


@router.post("/tickets/{ticket_id}/triage")
def triage_ticket(ticket_id: int, session: SessionDep, staff: RequestHandler) -> TicketDetailOut:
    ticket = get_ticket_or_404(session, ticket_id)
    if ticket.status not in (TicketStatus.NEW, TicketStatus.TRIAGED):
        raise HTTPException(409, "This ticket already has a reply")
    apply_triage(session, ticket, staff)
    return ticket


@router.post("/tickets/{ticket_id}/draft", status_code=201)
def draft_reply(ticket_id: int, session: SessionDep, staff: RequestHandler) -> TicketDetailOut:
    ticket = get_ticket_or_404(session, ticket_id)
    if ticket.status == TicketStatus.NEW:
        raise HTTPException(409, "Sort this ticket first")
    if ticket.status in (TicketStatus.APPROVED, TicketStatus.SOLVED):
        raise HTTPException(409, "This ticket is already answered")
    create_draft(session, ticket, staff)
    return ticket


# ---- Chat, live updates and questions ----------------------------------------------


@router.post("/tickets/{ticket_id}/messages", status_code=201)
def send_message(
    ticket_id: int, body: MessageText, session: SessionDep, staff: RequestHandler
) -> TicketDetailOut:
    """A reply that a person wrote. It is sent at once, and replaces any unsent AI draft."""
    ticket = get_ticket_or_404(session, ticket_id)
    chat.put_drafts_aside(ticket)
    chat.send_to_tenant(session, ticket, body.body, staff)
    session.commit()
    session.refresh(ticket)
    return ticket


@router.post("/tickets/{ticket_id}/solve")
def solve_ticket(ticket_id: int, session: SessionDep, staff: RequestHandler) -> TicketDetailOut:
    ticket = get_ticket_or_404(session, ticket_id)
    if ticket.status != TicketStatus.APPROVED:
        raise HTTPException(409, "Answer the tenant before marking this as solved")
    ticket.status = TicketStatus.SOLVED
    ticket.solved_at = utc_now()
    record(session, Action.REQUEST_SOLVED, staff=staff, ticket=ticket)
    session.commit()
    return ticket


@router.post("/ask")
def ask_about_requests(body: Question, session: SessionDep, _staff: RequestHandler) -> Answer:
    answer, tickets = ask(session, body)
    return Answer(answer=answer, tickets=tickets)


@router.get("/live")
def live_board(
    request: Request,
    factory: SessionFactoryDep,
    authorization: Annotated[str | None, Header()] = None,
):
    """Says "changed" whenever anything happens.

    It doesn't use RequestHandler: that would hold a database connection for minutes, and count
    an open browser tab as activity, so an idle person would never be signed out.
    """
    with factory() as session:
        find_session(session, authorization)
    return live_stream(request, factory, latest_change)
