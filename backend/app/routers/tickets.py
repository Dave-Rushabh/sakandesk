"""Ticket endpoints. Node equivalent: an Express Router.

@router.get("") does the job of router.get("/", handler).
These are plain `def` functions, so FastAPI runs each one in a thread and a slow Claude call
doesn't block other requests. Step 7 of the learning path compares this with async/await.
"""

import logging
from datetime import date

from anthropic import APIError
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import SessionDep
from app.models import Lease, Ticket, TicketStatus, Unit, Urgency
from app.schemas import TicketCreate, TicketDetailOut, TicketOut, UnitWithTenantOut
from app.services.claude_client import AIResponseError, BudgetExceededError
from app.services.drafting import create_draft
from app.services.triage import triage_text

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["tickets"])


def get_ticket_or_404(session: Session, ticket_id: int) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket


def current_lease(session: Session, unit_id: int) -> Lease | None:
    today = date.today()
    return session.scalar(
        select(Lease).where(
            Lease.unit_id == unit_id, Lease.start_date <= today, Lease.end_date >= today
        )
    )


def apply_triage(session: Session, ticket: Ticket) -> None:
    result = triage_text(session, ticket.text, ticket_id=ticket.id)
    # model_dump() turns the Pydantic object into a dict, and setattr is ticket[key] = value.
    for field, value in result.model_dump().items():
        setattr(ticket, field, value)
    ticket.status = TicketStatus.TRIAGED
    session.commit()


@router.get("/units")
def list_units(session: SessionDep) -> list[UnitWithTenantOut]:
    today = date.today()
    units = session.scalars(
        select(Unit)
        .options(selectinload(Unit.building), selectinload(Unit.leases).selectinload(Lease.tenant))
        .order_by(Unit.building_id, Unit.floor, Unit.number)
    )
    result = []
    for unit in units:
        active = [x for x in unit.leases if x.start_date <= today <= x.end_date]
        result.append(
            UnitWithTenantOut(
                id=unit.id,
                floor=unit.floor,
                number=unit.number,
                building=unit.building,
                tenant_name=active[0].tenant.name if active else None,
            )
        )
    return result


@router.get("/tickets")
def list_tickets(
    session: SessionDep, status: TicketStatus | None = None, urgency: Urgency | None = None
) -> list[TicketOut]:
    """Parameters that aren't in the path become the query string: ?status=new&urgency=high"""
    query = (
        select(Ticket)
        .options(selectinload(Ticket.tenant), selectinload(Ticket.unit).selectinload(Unit.building))
        .order_by(Ticket.created_at.desc())
    )
    if status:
        query = query.where(Ticket.status == status)
    if urgency:
        query = query.where(Ticket.urgency == urgency)
    return session.scalars(query).all()


@router.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int, session: SessionDep) -> TicketDetailOut:
    return get_ticket_or_404(session, ticket_id)


@router.post("/tickets", status_code=201)
def create_ticket(body: TicketCreate, session: SessionDep) -> TicketDetailOut:
    lease = current_lease(session, body.unit_id)
    if lease is None:
        raise HTTPException(404, "No tenant lives in this unit")
    ticket = Ticket(tenant_id=lease.tenant_id, unit_id=body.unit_id, text=body.text)
    session.add(ticket)
    session.commit()  # Save first, so an AI problem can never lose a tenant's request.
    try:
        apply_triage(session, ticket)
    except APIError, AIResponseError, BudgetExceededError:
        logger.exception("Triage failed for ticket %s. It stays 'new' for staff.", ticket.id)
    return ticket


@router.post("/tickets/{ticket_id}/triage")
def triage_ticket(ticket_id: int, session: SessionDep) -> TicketDetailOut:
    ticket = get_ticket_or_404(session, ticket_id)
    if ticket.status not in (TicketStatus.NEW, TicketStatus.TRIAGED):
        raise HTTPException(409, "This ticket already has a reply")
    apply_triage(session, ticket)
    return ticket


@router.post("/tickets/{ticket_id}/draft", status_code=201)
def draft_reply(ticket_id: int, session: SessionDep) -> TicketDetailOut:
    ticket = get_ticket_or_404(session, ticket_id)
    if ticket.status == TicketStatus.NEW:
        raise HTTPException(409, "Sort this ticket first")
    if ticket.status == TicketStatus.APPROVED:
        raise HTTPException(409, "This ticket already has an approved reply")
    create_draft(session, ticket)
    return ticket
