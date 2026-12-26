"""Where the property company's own website sends its tenants' requests.

    POST /api/intake/requests     header: X-Intake-Key

This key opens nothing else. If it leaks, someone can send requests, but can't read any.
"""

from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.db import SessionDep, SessionFactoryDep
from app.models import Action, Building, Lease, Ticket, TicketSource, Unit, utc_now
from app.routers.tickets import triage_or_leave_new
from app.schemas import BuildingName, IntakeReceipt, IntakeRequest
from app.security import require_intake_key
from app.services.directory import current_lease
from app.services.history import record

router = APIRouter(
    prefix="/api/intake", tags=["website requests"], dependencies=[Depends(require_intake_key)]
)

MAX_PER_HOME_PER_DAY = 5  # Stops one person from filling the board or using up the AI budget.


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
        return ticket_id and IntakeReceipt(reference=body.reference, ticket_id=ticket_id)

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
    return IntakeReceipt(reference=body.reference, ticket_id=ticket.id)
