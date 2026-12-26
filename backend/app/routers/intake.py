"""Where the property company's own website sends its tenants' requests.

    POST /api/intake/requests     header: X-Intake-Key

The answer contains the secret part of the tenant's own link. With it, and only with it, the
website can show that one request and its chat. If the key leaks, someone can send requests, but
can't read any without also having its link.
"""

from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Path, Request
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.db import SessionDep, SessionFactoryDep
from app.models import (
    Action,
    Author,
    Building,
    Lease,
    Message,
    Ticket,
    TicketSource,
    Unit,
    utc_now,
)
from app.routers.tickets import triage_or_leave_new
from app.schemas import (
    BuildingName,
    IntakeReceipt,
    IntakeRequest,
    MessageText,
    TrackedTicket,
)
from app.security import require_intake_key, ticket_id_from_token, track_token
from app.services import chat
from app.services.directory import current_lease
from app.services.history import record
from app.services.live import latest_change, live_stream

router = APIRouter(
    prefix="/api/intake", tags=["website requests"], dependencies=[Depends(require_intake_key)]
)

MAX_PER_HOME_PER_DAY = 5  # Stops one person from filling the board or using up the AI budget.


MAX_MESSAGES_PER_HOUR = 20
LINK_WORKS_AFTER_SOLVED = timedelta(days=30)
Token = Annotated[str, Path(max_length=80)]


def receipt_for(reference: str, ticket_id: int) -> IntakeReceipt:
    return IntakeReceipt(
        reference=reference, ticket_id=ticket_id, track_token=track_token(ticket_id)
    )


def tracked_ticket(session: Session, token: str) -> Ticket:
    """Every reason for "no" gives the same answer, so guessing links teaches nothing."""
    ticket_id = ticket_id_from_token(token)
    ticket = session.get(Ticket, ticket_id) if ticket_id else None
    if (
        ticket is None
        or ticket.source != TicketSource.WEBSITE
        or (ticket.solved_at and utc_now() - ticket.solved_at > LINK_WORKS_AFTER_SOLVED)
    ):
        raise HTTPException(404, "This link doesn't work")
    return ticket


def sort_later(factory: sessionmaker[Session], ticket_id: int) -> None:
    """Runs after the website has its answer, so the tenant never waits for the AI."""
    with factory() as session:
        triage_or_leave_new(session, session.get(Ticket, ticket_id))


@router.get("/buildings")
def building_names(session: SessionDep) -> list[BuildingName]:
    """For the website's list of buildings. Names only: no homes and no tenants."""
    return session.scalars(select(Building).order_by(Building.name_en)).all()


@router.post("/requests", status_code=201)
def receive_request(
    body: IntakeRequest,
    session: SessionDep,
    factory: SessionFactoryDep,
    background: BackgroundTasks,
) -> IntakeReceipt:
    def already_received() -> IntakeReceipt | None:
        ticket_id = session.scalar(
            select(Ticket.id).where(Ticket.external_reference == body.reference)
        )
        return ticket_id and receipt_for(body.reference, ticket_id)

    if receipt := already_received():  # The website tried again. Same answer, no second ticket.
        return receipt

    lease = session.scalar(
        select(Lease)
        .join(Lease.unit)
        .join(Unit.building)
        .where(
            or_(
                func.lower(Building.name_en) == body.building.lower(),
                Building.name_ar == body.building,
            ),
            Unit.number == body.unit,
            current_lease(),
        )
    )
    if lease is None:
        raise HTTPException(422, "We can't find this home. Check the building and number.")
    today = session.scalar(
        select(func.count(Ticket.id)).where(
            Ticket.unit_id == lease.unit_id,
            Ticket.source == TicketSource.WEBSITE,
            Ticket.created_at > utc_now() - timedelta(days=1),
        )
    )
    if today >= MAX_PER_HOME_PER_DAY:
        raise HTTPException(429, "Too many requests from this home today. Please call us.")

    ticket = Ticket(
        tenant_id=lease.tenant_id,
        unit_id=lease.unit_id,
        text=body.message,
        source=TicketSource.WEBSITE,
        contact_name=body.name,
        contact_phone=body.phone or None,
        external_reference=body.reference,
    )
    session.add(ticket)
    try:
        session.flush()
    except IntegrityError:  # The same request arrived twice at the same moment.
        session.rollback()
        return already_received()
    record(session, Action.REQUEST_RECEIVED, ticket=ticket, source=ticket.source)
    session.commit()
    background.add_task(sort_later, factory, ticket.id)
    return receipt_for(body.reference, ticket.id)


# ---- The tenant's own page ---------------------------------------------------------


def check_message_later(factory: sessionmaker[Session], ticket_id: int, body: str) -> None:
    with factory() as session:
        chat.raise_urgency_if_needed(session, session.get(Ticket, ticket_id), body)


@router.get("/track/{token}")
def track_request(token: Token, session: SessionDep) -> TrackedTicket:
    return tracked_ticket(session, token)


@router.post("/track/{token}/messages", status_code=201)
def write_to_team(
    token: Token,
    body: MessageText,
    session: SessionDep,
    factory: SessionFactoryDep,
    background: BackgroundTasks,
) -> TrackedTicket:
    ticket = tracked_ticket(session, token)
    last_hour = session.scalar(
        select(func.count(Message.id)).where(
            Message.ticket_id == ticket.id,
            Message.author == Author.TENANT,
            Message.created_at > utc_now() - timedelta(hours=1),
        )
    )
    if last_hour >= MAX_MESSAGES_PER_HOUR:
        raise HTTPException(429, "Too many messages. Please wait a little.")
    chat.receive_from_tenant(session, ticket, body.body)
    session.commit()
    session.refresh(ticket)
    background.add_task(check_message_later, factory, ticket.id, body.body)
    return ticket


@router.get("/track/{token}/live")
def live_request(token: Token, request: Request, factory: SessionFactoryDep):
    with factory() as session:
        ticket_id = tracked_ticket(session, token).id
    return live_stream(request, factory, lambda session: latest_change(session, ticket_id))
