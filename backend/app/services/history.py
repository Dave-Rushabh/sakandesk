"""Writes the action history.

`record` never commits. The event is saved together with the change it describes, so there
is no change without a record, and no record of something that didn't happen.
"""

from sqlalchemy.orm import Session

from app.models import Action, HistoryEvent, Staff, Ticket


def record(
    session: Session,
    action: Action,
    *,
    staff: Staff | None = None,
    ticket: Ticket | None = None,
    **details,
) -> None:
    session.add(
        HistoryEvent(
            action=action,
            staff_id=staff.id if staff else None,
            actor=staff.name if staff else None,
            ticket_id=ticket.id if ticket else None,
            details=details,
        )
    )
