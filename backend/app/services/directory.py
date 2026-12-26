"""Finding things: search, paging, and the buildings to draw."""

from datetime import date

from sqlalchemy import Select, case, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Building, Lease, Tenant, Ticket, TicketStatus, Unit, Urgency
from app.schemas import BuildingView, LitHome, UnitView

# Lower is more urgent. Requests that aren't sorted yet come first, so nobody misses them.
URGENCY_RANK = case(
    {Urgency.EMERGENCY: 0, Urgency.HIGH: 1, Urgency.NORMAL: 2, Urgency.LOW: 3},
    value=Ticket.urgency,
    else_=-1,
)


def matches(query: Select, text: str | None, *columns) -> Select:
    """Every word must appear in at least one column: "dhow 504" finds home 504 in Dhow Tower.

    autoescape makes % and _ ordinary characters. The words are always sent to the database as
    data, never pasted into the SQL, so they can't change the query.
    """
    for word in (text or "").split()[:6]:
        query = query.where(or_(*(column.icontains(word, autoescape=True) for column in columns)))
    return query


def current_lease():
    today = date.today()
    return (Lease.start_date <= today) & (Lease.end_date >= today)


def find_tickets(text: str | None, *, answered: bool = False) -> Select:
    query = select(Ticket).join(Ticket.unit).join(Unit.building).join(Ticket.tenant)
    is_answered = Ticket.status.in_([TicketStatus.APPROVED, TicketStatus.SOLVED])
    query = query.where(is_answered if answered else ~is_answered)
    return matches(
        query,
        text,
        Ticket.text,
        Ticket.summary_en,
        Ticket.summary_ar,
        Ticket.contact_name,
        Tenant.name,
        Unit.number,
        Building.name_en,
        Building.name_ar,
    )


def find_homes(text: str | None) -> Select:
    """Homes with a tenant today."""
    query = select(Unit).join(Unit.building).join(Unit.leases).join(Lease.tenant)
    return matches(
        query.where(current_lease()), text, Unit.number, Tenant.name, Building.name_en,
        Building.name_ar,
    )  # fmt: skip


def view_building(session: Session, building: Building) -> BuildingView:
    names = dict(
        session.execute(
            select(Lease.unit_id, Tenant.name)
            .join(Lease.tenant)
            .join(Lease.unit)
            .where(Unit.building_id == building.id, current_lease())
        ).all()
    )
    units = session.scalars(
        select(Unit).where(Unit.building_id == building.id).order_by(Unit.floor, Unit.number)
    )
    return BuildingView(
        id=building.id,
        name_en=building.name_en,
        name_ar=building.name_ar,
        units=[
            UnitView(id=x.id, floor=x.floor, number=x.number, tenant_name=names.get(x.id))
            for x in units
        ],
        lit=[],
    )


def skyline(session: Session, found: Select, how_many: int = 2) -> list[BuildingView]:
    """The buildings to draw: those with the most urgent of the requests that were found.

    Only two are ever sent, so the page stays fast with two buildings or two thousand.
    """
    top = session.execute(
        found.with_only_columns(Unit.building_id)
        .group_by(Unit.building_id)
        .order_by(func.min(URGENCY_RANK), func.count().desc(), Unit.building_id)
        .limit(how_many)
    )
    ids = [row[0] for row in top]
    if not ids:
        ids = list(session.scalars(select(Building.id).order_by(Building.id).limit(how_many)))
    views = []
    for building_id in sorted(ids):
        view = view_building(session, session.get(Building, building_id))
        homes = session.execute(
            found.with_only_columns(Ticket.unit_id, Ticket.id, Ticket.urgency, Ticket.status)
            .where(Unit.building_id == building_id)
            .order_by(URGENCY_RANK, Ticket.id)
        )
        seen: set[int] = set()
        for unit_id, ticket_id, urgency, status in homes:
            if unit_id not in seen:  # One window shows its most urgent request.
                seen.add(unit_id)
                answered = status in (TicketStatus.APPROVED, TicketStatus.SOLVED)
                view.lit.append(
                    LitHome(
                        unit_id=unit_id, ticket_id=ticket_id, urgency=urgency, answered=answered
                    )
                )
        views.append(view)
    return views


with_places = (
    selectinload(Ticket.tenant),
    selectinload(Ticket.unit).selectinload(Unit.building),
)


def count(session: Session, query: Select) -> int:
    return session.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
